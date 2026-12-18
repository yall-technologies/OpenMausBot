"""One job: export verified pairs, never a wrong verdict or a private schema."""

import json
import shutil
import subprocess
from pathlib import Path

from orchestrator.db import distill_io

PRIVATE = ("horsegpt_lockbox", "yalls_id", "mail")


class DistillRefused(Exception):
    pass


def _clean(text: str) -> bool:
    folded = text.lower()
    return not any(name in folded for name in PRIVATE)


def pairs(conn) -> list[dict]:
    found = []
    for step in distill_io.verified_steps(conn):
        verdict = distill_io.verdict(conn, step["item_id"])
        if verdict == "wrong":
            continue
        text = distill_io.brief_text(conn, step["item_id"])
        if not _clean(text):
            continue
        found.append({
            "item_id": step["item_id"],
            "role": step["workspace"],
            "verdict": verdict,
            "cause_tags": distill_io.cause_tags(conn, step["workspace"]),
            "passed_first": distill_io.passed_first(conn, step["workspace"]),
            "text": text,
        })
    return found


def gitleaks_clean(path: Path) -> bool:
    if shutil.which("gitleaks") is None:
        raise DistillRefused("gitleaks is not installed")
    completed = subprocess.run(
        ["gitleaks", "detect", "--no-git", "--source", str(path), "--no-banner", "--exit-code", "1"],
        capture_output=True, text=True, check=False,
    )
    return completed.returncode == 0


def export(conn, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "pairs.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in pairs(conn)))
    if not gitleaks_clean(path):
        path.unlink()
        raise DistillRefused("gitleaks found a secret in the export")
    return path


def write_pairs(pairs: list[dict], path: Path) -> int:
    lines = [json.dumps({"prompt": row["prompt"], "completion": row["completion"]}) for row in pairs]
    path.write_text("\n".join(lines) + ("\n" if lines else ""))
    return len(lines)
