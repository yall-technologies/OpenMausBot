"""Label a job. Overrides only raise risk, size, or vision."""

import json
from pathlib import Path

KINDS = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "task_kinds.json").read_text())
HIGH = ("migration", "security", "sign-in", "payment", "key")


def classify(text: str, files: int = 1, lines: int = 1, image: bool = False, said: dict | None = None) -> dict:
    lower = text.lower()
    kind = "chore"
    for name in KINDS:
        if name.replace("_", " ") in lower or name in lower:
            kind = name
            break
    if "page" in lower:
        kind = "page"
    if "migration" in lower:
        kind = "db_migration"
    risk = "low"
    size = "S"
    if lines > 80:
        size = "M"
    if lines > 400 or files > 8:
        size = "L"
        risk = "medium"
    if any(word in lower for word in HIGH):
        risk = "high"
    needs_vision = image
    needs_long_context = lines > 800 or "long context" in lower
    if said:
        order_risk = {"low": 0, "medium": 1, "high": 2}
        order_size = {"S": 0, "M": 1, "L": 2}
        if order_risk[said.get("risk", risk)] > order_risk[risk]:
            risk = said["risk"]
        if order_size[said.get("size", size)] > order_size[size]:
            size = said["size"]
        needs_vision = needs_vision or bool(said.get("needs_vision"))
        needs_long_context = needs_long_context or bool(said.get("needs_long_context"))
    if kind not in KINDS:
        kind = "chore"
    return {
        "task_kind": kind, "size": size, "risk": risk,
        "needs_vision": needs_vision, "needs_long_context": needs_long_context,
    }
