"""Validate a work order against the studio schema. Three tests are the minimum."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "control" / "schemas" / "work_order.schema.json"


def validate(order: dict) -> list[str]:
    schema = json.loads(SCHEMA.read_text())
    errors = []
    for name in schema["required"]:
        if name not in order:
            errors.append(f"missing {name}")
    for name, rule in schema["properties"].items():
        if name not in order:
            continue
        value = order[name]
        if rule["type"] == "string":
            if not isinstance(value, str) or len(value) < rule.get("minLength", 0):
                errors.append(f"{name} is empty")
        elif rule["type"] == "array":
            if not isinstance(value, list):
                errors.append(f"{name} is not a list")
            elif len(value) < rule.get("minItems", 0):
                errors.append(f"{name} needs {rule['minItems']}")
    extra = set(order) - set(schema["properties"])
    errors.extend(f"unknown {name}" for name in sorted(extra))
    return errors
