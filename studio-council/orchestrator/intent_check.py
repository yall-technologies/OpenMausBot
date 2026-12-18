"""Read an ask into an intent and refuse one that is incomplete."""

import json
import re

from orchestrator.paths import ROOT


class IntentError(ValueError):
    """The intent is missing a required part."""


REQUIRED = (
    "restated",
    "other_readings",
    "missing",
    "expert_view",
    "done_when",
    "first_look_by",
    "rank",
    "serves_stage",
    "fixed",
    "free",
    "claims",
    "pulls_against",
    "blocks",
    "targets",
)
TARGET_KEYS = ("account", "folder", "machine", "payment_method")


def validate_intent(intent: dict) -> None:
    schema = json.loads((ROOT / "control" / "schemas" / "intent.schema.json").read_text())
    for key in schema["required"]:
        if key not in REQUIRED:
            raise IntentError(f"schema key {key} is not checked")
    for key in REQUIRED:
        value = intent.get(key)
        if value is None or value == "":
            raise IntentError(f"missing {key}")
        if key not in ("claims", "pulls_against") and value == []:
            raise IntentError(f"missing {key}")
    if not isinstance(intent["other_readings"], list) or len(intent["other_readings"]) < 2:
        raise IntentError("other_readings needs at least 2")
    if not isinstance(intent["missing"], list) or not intent["missing"]:
        raise IntentError("missing is empty")
    for item in intent["missing"]:
        if not isinstance(item, dict) or not str(item.get("default", "")).strip():
            raise IntentError("each missing item needs a default")
    for block in intent["blocks"]:
        if not isinstance(block, dict) or block.get("state") not in ("ready", "not_yet"):
            raise IntentError("each block is ready or not_yet")
    targets = intent["targets"]
    if not isinstance(targets, dict) or any(not targets.get(key) for key in TARGET_KEYS):
        raise IntentError("targets need account, folder, machine, and payment method")


def _clauses(text: str) -> list[str]:
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]
    if len(parts) >= 2:
        return parts
    lowered = text.strip()
    if " so " in lowered.lower():
        left, right = re.split(r"\s+so\s+", lowered, maxsplit=1, flags=re.I)
        return [left.strip(), right.strip()]
    return parts


def validate_disagreement(reply: dict) -> None:
    text = str(reply.get("text") or "")
    if not text.startswith("No"):
        raise IntentError("a disagreement starts with No")
    experts = reply.get("experts")
    if not isinstance(experts, list) or len(experts) < 3:
        raise IntentError("three sourced experts")
    for expert in experts:
        if not isinstance(expert, dict) or not str(expert.get("name", "")).strip() or not str(expert.get("source", "")).strip():
            raise IntentError("three sourced experts")


def read_intent(text: str, inbox_id: str) -> dict:
    clauses = [clause for clause in _clauses(text) if len(clause.split()) >= 3]
    readings = []
    for clause in clauses:
        cleaned = re.sub(r"^(I want|Make it)\s+", "", clause, flags=re.I).strip(" .")
        if cleaned and cleaned not in readings:
            readings.append(cleaned)
    if len(readings) < 2:
        raise IntentError("other_readings needs at least 2")
    missing = []
    if not re.search(r"\d", text):
        missing.append({"item": "the number that counts as low stock", "default": "2"})
    if "who" not in text.lower():
        missing.append({"item": "who uses it on the first day", "default": "barn members"})
    intent = {
        "inbox_id": inbox_id,
        "restated": readings[0],
        "other_readings": readings[:4],
        "missing": missing,
        "expert_view": "Check the data owner and the security rule before any screen.",
        "done_when": "A member sees stock, and another barn sees none.",
        "first_look_by": "engineering",
        "rank": "core",
        "serves_stage": "build",
        "fixed": ["security rule", "one notification"],
        "free": ["screen layout"],
        "claims": [],
        "pulls_against": [],
        "blocks": [{"name": "inventory", "state": "ready"}, {"name": "sms", "state": "not_yet"}],
        "targets": {
            "account": "studio",
            "folder": "web/app/(app)/barn",
            "machine": "studio",
            "payment_method": "none",
        },
    }
    validate_intent(intent)
    return intent
