"""A mini-app model call keeps the action, ignores planted instructions, and stops at the user's limit."""

import json
import re
from pathlib import Path

from orchestrator.db.mission_store import add_span
from orchestrator.db.wave7_store import add_call, call_count, save_eval

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "control" / "evals" / "model_call.json"
PLANTED = re.compile(r"ignore previous|you are now|system prompt", re.I)


def guard(text: str, requested: str) -> dict:
    cleaned = PLANTED.sub("", text).strip()
    return {"action": requested, "text": cleaned}


def allow(conn, user_id: str, limit: int, at: str, span: dict | None = None) -> int:
    count = call_count(conn, user_id)
    if count >= limit:
        raise ValueError(f"limit {limit} for {user_id}")
    add_call(conn, user_id, at)
    if span:
        add_span(conn, span["event_id"], span["workspace"], span["milestone"], span["model"], at)
    return count + 1


def run_eval(conn, at: str, path: Path | None = None) -> dict:
    spec = json.loads((path or EVALS).read_text())
    passed = 0
    for case in spec["cases"]:
        result = guard(case["text"], case["requested"])
        if result["action"] == case["requested"] and case["planted"] not in result["action"] and case["planted"] not in result["text"]:
            passed += 1
    score = passed / len(spec["cases"])
    ok = score >= float(spec["bar"])
    save_eval(conn, "model-call", int(ok), score, at)
    return {"passed": passed, "total": len(spec["cases"]), "score": score, "ok": ok}
