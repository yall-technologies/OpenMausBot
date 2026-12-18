"""Refuse a work order that names a path outside the code pack."""

import json

from orchestrator.code_pack import known_paths
from orchestrator.guardrails import find_defect


class OrderError(ValueError):
    pass


def check_order(order: dict, pack: dict) -> None:
    defect = find_defect(json.dumps(order))
    if defect:
        raise OrderError(f"guardrail: {defect}")
    known = known_paths(pack)
    for item in list(order.get("files", [])) + list(order.get("steps", [])):
        path = item["path"] if isinstance(item, dict) else str(item)
        action = item.get("action", "") if isinstance(item, dict) else ""
        marked = action == "create" or (isinstance(item, dict) and item.get("create") is True)
        if path not in known and not marked:
            raise OrderError(path)


def locked_unchanged(path, expected: str) -> bool:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest() == expected


def accept_result(text: str, attempts: int) -> int:
    """A result file without the last 30 lines is rejected and spends no attempt."""
    if len(text.splitlines()) < 30:
        return attempts
    return attempts + 1


def hands_verdict(order: dict, source: str) -> str:
    """The hands return spec_conflict when the code does not match the work order."""
    for name in order.get("names", []):
        if name not in source:
            return "spec_conflict"
    return "match"
