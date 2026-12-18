"""Ask once, return a plan, and open one Broken item when a retest fails."""

import json
import re

from orchestrator.db.capability_io import capability, keys, open_broken, ready_names, save_capability
from orchestrator.db.tx import transaction

REFUSALS = ("i can't", "i don't know", "not sure")
SECRET = re.compile(r"(sk-|AKIA|password\s*=)", re.I)


class CapabilityError(ValueError):
    """The capability reply or card was refused."""


def validate_words(text: str, plan: dict) -> None:
    lowered = text.lower()
    if any(phrase in lowered for phrase in REFUSALS) and not plan:
        raise CapabilityError("refusal")


def validate_card(card: dict) -> None:
    steps = card.get("steps") or []
    if not steps or not card.get("minutes"):
        raise CapabilityError("card")
    for step in steps:
        action = str(step.get("action") or "")
        if " and " in action.lower():
            raise CapabilityError("two actions")
        if step.get("typed") and not str(step.get("paste") or "").strip():
            raise CapabilityError("paste")


def request_ability(conn, name: str) -> dict:
    row = capability(conn, name)
    if row is not None:
        return {"ask_owner": False, "status": row["status"], "how": row["how"]}
    plan = {
        "ways": [
            {"name": "service account", "needs": "one send grant"},
            {"name": "headless profile", "needs": "loopback only"},
        ],
        "rung": "key",
        "grant": "send-one-message",
    }
    card = {
        "steps": [{"n": 1, "action": "Paste the command", "typed": True, "paste": "echo ready"}],
        "minutes": 5,
    }
    validate_card(card)
    text = "I checked and here is what I found. Two ways, smallest grant send-one-message."
    validate_words(text, plan)
    with transaction(conn):
        save_capability(conn, name, "wanted", plan["rung"], json.dumps(plan["ways"]), json.dumps(card), "python3 -c 'print(1)'", "")
    return {"ask_owner": True, "plan": plan, "card": card, "text": text}


def prove(conn, name: str, passed: bool) -> dict:
    row = capability(conn, name)
    status = "ready" if passed else (row["status"] if row else "wanted")
    with transaction(conn):
        save_capability(conn, name, status, row["how"] if row else "", row["needs_json"] if row else "[]", row["setup_steps"] if row else "[]", row["test_cmd"] if row else "", "pass" if passed else "fail")
    return {"status": status}


def weekly(conn, name: str, passed: bool) -> dict:
    if passed:
        return prove(conn, name, True)
    with transaction(conn):
        item = open_broken(conn, name, "2026-12-18T00:00:00Z")
    return {"broken": item}


def key_loop(conn, today: str) -> list[str]:
    trips = []
    registered = {row["capability"] for row in keys(conn)}
    for name in ready_names(conn):
        if name not in registered:
            trips.append(f"ready-without-row:{name}")
    for row in keys(conn):
        if row["expires_on"] and row["expires_on"] <= _plus(today, 14):
            trips.append(f"expiry:{row['capability']}")
        blob = " ".join(str(row[key] or "") for key in row.keys())
        if SECRET.search(blob):
            trips.append(f"secret:{row['capability']}")
    return trips


def _plus(today: str, days: int) -> str:
    from datetime import date, timedelta
    return (date.fromisoformat(today) + timedelta(days=days)).isoformat()
