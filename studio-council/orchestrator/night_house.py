"""One job: run the night housekeeping tasks and log each result."""

import json
import sqlite3
import subprocess
from pathlib import Path

from orchestrator.db import night_io
from orchestrator.scratch_sweep import sweep


def push_local(studio: Path, log) -> None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(studio), "remote", "get-url", "origin"],
            capture_output=True, text=True, check=True,
        )
    except subprocess.CalledProcessError:
        log("push refused: no local bare remote")
        return
    url = completed.stdout.strip()
    if url.startswith("http") or url.startswith("git@") or "github.com" in url:
        log("push refused: product remote")
        return
    if not Path(url).is_dir():
        log("push refused: remote is not a local bare repo")
        return
    subprocess.run(
        ["git", "-C", str(studio), "push", "origin", "HEAD"],
        capture_output=True, text=True, check=True,
    )
    log(f"pushed {url}")


def idea_index(studio: Path) -> list[str]:
    found = []
    for path in sorted(studio.rglob("archive.json")):
        if path.is_file():
            found.append(str(path.relative_to(studio)))
    return found


def run(conn, studio: Path, tracker: Path, now: str, guard, log) -> None:
    day = studio / "reports" / "night" / now[:10]
    guard(day).mkdir(parents=True, exist_ok=True)
    distilled = night_io.distill_rows(conn)
    distill_path = guard(day / "distill.jsonl")
    distill_path.write_text("".join(json.dumps(dict(row)) + "\n" for row in distilled))
    log(f"distill {len(distilled)}")
    memory = night_io.memory_counts(conn)
    guard(day / "memory_steward.json").write_text(night_io.dumps(memory))
    log("memory " + " ".join(f"{row['trust']}={row['n']}" for row in memory))
    recalls = night_io.recall_rows(conn)
    guard(day / "recall_golden.jsonl").write_text("".join(json.dumps(dict(row)) + "\n" for row in recalls))
    log(f"recall_golden {len(recalls)}")
    backup_path = guard(day / "tracker.backup")
    if backup_path.exists():
        backup_path.unlink()
    copy = sqlite3.connect(backup_path)
    try:
        conn.backup(copy)
    finally:
        copy.close()
    log(f"backup {backup_path.stat().st_size}")
    push_local(studio, log)
    routes = night_io.route_counts(conn)
    guard(day / "routes_refresh.json").write_text(json.dumps(routes))
    log(f"route_log {routes['n']} pass_first {routes['pass_first']}")
    indexed = idea_index(studio)
    from orchestrator.guards import weekly
    from orchestrator.idea_index import rebuild
    weekly(studio)
    rebuild(conn, studio)
    guard(day / "idea_index.json").write_text(json.dumps(indexed))
    log(f"idea_index {len(indexed)}")
    removed = sweep(studio / "scratch", now)
    log(f"scratch {len(removed)}")
