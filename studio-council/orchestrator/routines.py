"""The one weekly @ops-support upkeep routine. It loads its prompt and writes a run."""

import hashlib
import json
from datetime import datetime
from pathlib import Path

from orchestrator.db.routine_store import add_run, runs_for
from orchestrator.loop_runner import report

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "control" / "routines" / "weekly_upkeep.json"


def load_weekly(path: Path | None = None) -> dict:
    spec_path = path or SPEC
    spec = json.loads(spec_path.read_text())
    body = (ROOT / spec["prompt"]).read_text()
    if spec["bot"] != "ops-support" or spec["cron"] != "0 9 * * 1" or not spec["enabled"]:
        raise ValueError("weekly upkeep must be the enabled Monday 09:00 ops-support routine")
    if spec["overlap"] != "skip" or int(spec["timeout_minutes"]) != 60:
        raise ValueError("weekly upkeep skips overlap and stops at 60 minutes")
    spec["body"] = body
    spec["prompt_sha"] = hashlib.sha256(body.encode()).hexdigest()
    return spec


def weekly_due(now: datetime, path: Path | None = None) -> bool:
    load_weekly(path)
    return now.weekday() == 0 and now.hour == 9 and now.minute == 0


def describe(path: Path | None = None) -> dict:
    spec = load_weekly(path)
    return {
        "id": spec["id"],
        "bot": spec["bot"],
        "cron": spec["cron"],
        "timezone": spec["timezone"],
        "enabled": spec["enabled"],
        "prompt_bytes": len(spec["body"]),
        "prompt_sha": spec["prompt_sha"],
    }


def same_week(left: str, right: str) -> bool:
    return datetime.fromisoformat(left).isocalendar()[:2] == datetime.fromisoformat(right).isocalendar()[:2]


def run_weekly(studio, at: str, path: Path | None = None) -> dict:
    spec = load_weekly(path)
    previous = next((row for row in runs_for(studio.unit.conn, spec["id"]) if same_week(row["started_at"], at)), None)
    if previous and spec["overlap"] == "skip":
        return {"id": previous["id"], "routine_id": spec["id"], "skipped": True, "result": previous["result"]}
    line = report(studio, datetime.fromisoformat(at))
    result = "fine" if line == "OK" else "broken"
    with studio.unit.transaction():
        row_id = add_run(studio.unit.conn, spec["id"], at, result, spec["prompt_sha"])
    return {"id": row_id, "routine_id": spec["id"], "skipped": False, "result": result, "prompt_sha": spec["prompt_sha"]}
