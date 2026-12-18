"""Validate one council reply. A broken reply is re-asked once, then failed."""

import json
from pathlib import Path

SCHEMAS = Path(__file__).resolve().parents[1] / "control" / "schemas"


def schema_order(name: str) -> list[str]:
    payload = json.loads((SCHEMAS / name).read_text())
    return list(payload["properties"])


def _check(value, schema: dict) -> None:
    if schema.get("type") == "object" and not isinstance(value, dict):
        raise ValueError("expected an object")
    if not isinstance(value, dict):
        raise ValueError("expected an object")
    for key in schema.get("required", []):
        if key not in value:
            raise ValueError(f"missing {key}")


def take_reply(raw: str, schema: dict, ask) -> dict:
    error = _read(raw, schema)
    if error is None:
        return {"ok": True, "value": json.loads(raw), "asks": 1, "failed": False}
    second = ask(error)
    if _read(second, schema) is None:
        return {"ok": True, "value": json.loads(second), "asks": 2, "failed": False}
    return {"ok": False, "value": None, "asks": 2, "failed": True, "error": error}


def _read(raw: str, schema: dict) -> str | None:
    try:
        value = json.loads(raw)
        _check(value, schema)
    except (ValueError, json.JSONDecodeError) as exc:
        return str(exc)
    return None
