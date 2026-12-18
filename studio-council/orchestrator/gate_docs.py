"""Required documents before BUILD. A missing one goes back to its owner."""

import json

from orchestrator.paths import ROOT

ALWAYS = ("ai_boundary", "threat_model", "data_map", "alternatives", "unit_cost", "launch")
CHARGES = ("billing",)
OWNERS = {
    "ai_boundary": "architect",
    "threat_model": "architect",
    "data_map": "ops-support",
    "alternatives": "product",
    "unit_cost": "money",
    "launch": "product",
    "billing": "money",
}


class GateDocError(ValueError):
    """The plan was sent back to the owning specialist."""


def required_for(kind: str) -> list[str]:
    names = list(ALWAYS)
    if kind == "charges":
        names.extend(CHARGES)
    return names


def before_build(kind: str, present: list[str]) -> dict:
    missing = [name for name in required_for(kind) if name not in present]
    if missing:
        owner = OWNERS[missing[0]]
        raise GateDocError(f"sent back to {owner}: {missing[0]}")
    return {"ok": True}


def schema_accepts(name: str, document: dict) -> bool:
    schema = json.loads((ROOT / "control" / "schemas" / f"{name}.schema.json").read_text())
    for key in schema["required"]:
        value = document.get(key)
        if value is None or value == "" or value == []:
            return False
    minimum = schema.get("minItems", {}).get("alternatives")
    if minimum and isinstance(document.get("alternatives"), list) and len(document["alternatives"]) < minimum:
        return False
    return True
