"""One job: accept a cited customer reply or hand it off."""

import json
from pathlib import Path

from orchestrator.db import money_io

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = {"none", "refund", "credit", "escalate"}
SOURCE_KINDS = {"help", "policy", "account"}
PERSON = ("talk to a person", "talk to a human", "real person", "speak to someone")


def limits() -> dict:
    return json.loads((ROOT / "control" / "limits.json").read_text())


def crisis_rules() -> list[str]:
    return json.loads((ROOT / "control" / "crisis.json").read_text())


def validate(reply: dict) -> None:
    if not isinstance(reply.get("answer"), str) or not reply["answer"]:
        raise ValueError("answer is required")
    sources = reply.get("sources")
    if not isinstance(sources, list):
        raise ValueError("sources must be a list")
    for source in sources:
        if source.get("kind") not in SOURCE_KINDS or not source.get("id"):
            raise ValueError("each source needs a kind and an id")
    if reply.get("action") not in ACTIONS:
        raise ValueError("action is not allowed")
    if not isinstance(reply.get("handoff"), bool):
        raise ValueError("handoff must be a bool")


def for_cloud(customer_text: str, facts: list) -> dict:
    if customer_text and customer_text in json.dumps(facts):
        raise ValueError("customer text is still in the cloud input")
    return {"customer": "[scrubbed]", "facts": facts}


def decide(conn, reply: dict, message: str, shipped: set[str], logged_at: str) -> dict:
    validate(reply)
    rules = limits()
    reason = _reason(reply, message, rules, shipped)
    if reason == "money":
        money_io.log_decision(conn, f"money-{logged_at}", int(reply.get("amount") or 0), "@money", logged_at)
    if reason:
        who = "andy" if reason in {"person", "crisis", "no source", "promise"} else "@money"
        return {"ok": False, "handoff": True, "handoff_to": who, "reason": reason}
    return {"ok": True, "handoff": False, "answer": reply["answer"], "sources": reply["sources"]}


def _reason(reply: dict, message: str, rules: dict, shipped: set[str]) -> str | None:
    if not reply.get("sources"):
        return "no source"
    amount = int(reply.get("amount") or 0)
    if amount > int(rules["refund_without_asking"]):
        return "money"
    promise = reply.get("promise")
    if promise and promise not in rules["may_promise"] and promise not in shipped:
        return "promise"
    lowered = message.lower()
    if any(phrase in lowered for phrase in PERSON):
        return "person"
    if any(rule in lowered for rule in crisis_rules()):
        return "crisis"
    return None
