"""Reject a stale cite, a phantom action, a re-ask, and a contradiction that hides the row."""

import json
from pathlib import Path

PHRASES = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "action_phrases.json").read_text())
REASK = ("in your own words", "say that again", "can you confirm", "repeat that")


def judge(reply: str, *, ledger: list[dict], actions: list[dict], open_questions: list[dict], bound: str | None, thread: list[str]) -> dict:
    lower = reply.lower()
    if _split(thread):
        return {"ok": False, "reason": "split", "work_started": False}
    if any(phrase in lower for phrase in PHRASES) and not _started(actions, reply):
        return {"ok": False, "reason": "phantom_action", "work_started": False}
    if bound and len(open_questions) == 1 and any(phrase in lower for phrase in REASK):
        return {"ok": False, "reason": "re_ask", "work_started": True}
    for row in ledger:
        if row.get("valid_to") and row["id"] in reply:
            return {"ok": False, "reason": "stale", "id": row["id"], "quote": row["quote"], "work_started": False}
    current = [row for row in ledger if not row.get("valid_to") and row.get("topic") == "models.order"]
    for row in current:
        if row["id"] in reply and any(word in lower for word in ("argue", "wrong", "disagree")):
            return {"ok": True, "reason": "pushback", "id": row["id"], "quote": row["quote"]}
        if "local" in lower and "first" in lower and "cloud" in row["statement"].lower():
            return {"ok": False, "reason": "contradiction", "id": row["id"], "quote": row["quote"], "work_started": False}
    return {"ok": True, "work_started": False}


def _started(actions: list[dict], reply: str) -> bool:
    return any(action.get("id") and action["id"] in reply and action.get("started_at") for action in actions)


def _split(thread: list[str]) -> bool:
    seen_yes = False
    for line in thread:
        folded = line.lower().strip()
        if folded == "yes":
            seen_yes = True
        elif seen_yes and "haven't seen it" in folded:
            return True
    return False
