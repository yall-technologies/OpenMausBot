"""Each release stage runs a health check, the error budget, and a probe command."""

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from orchestrator.db.release_store import log_release
from orchestrator.error_budget import budget_spent

STAGES = ("family", "small", "everyone")


def head_sha(repo: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return proc.stdout.strip()


def http_status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return int(exc.code)
    except OSError:
        return 0


def run_probe(command: str, health_url: str, conn) -> tuple[int, dict]:
    metrics: dict = {}
    status = http_status(health_url)
    metrics["health"] = status
    if status != 200:
        return 1, metrics
    if budget_spent(conn):
        metrics["budget_spent"] = True
        return 10, metrics
    metrics["budget_spent"] = False
    proc = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
    metrics["stdout"] = (proc.stdout or "")[-300:]
    return proc.returncode, metrics


def run_release(conn, commands: dict[str, str], health_url: str, repo: Path, at: str) -> dict:
    sha = head_sha(repo)
    reached = []
    for stage in STAGES:
        command = commands[stage]
        exit_code, metrics = run_probe(command, health_url, conn)
        bad = exit_code != 0
        log_release(conn, "rolled_back" if bad else stage, int(bad), at, exit_code, sha, json.dumps(metrics))
        reached.append(stage)
        if bad:
            return {"final": "rolled_back", "reached": reached, "commit_sha": sha, "probe_exit": exit_code}
    return {"final": "everyone", "reached": reached, "commit_sha": sha, "probe_exit": 0}
