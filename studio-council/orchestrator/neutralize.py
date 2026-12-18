"""Hide the Owner's preference from stage 1. The chairman still sees it."""

import re


def neutralize(text: str) -> dict:
    match = re.match(r"I want (.+?) because I think (.+?) is best\.?$", text.strip(), re.I)
    if not match:
        return {"stage1": text, "chairman": text}
    return {
        "stage1": f"What is the best way to {match.group(1).strip()}?",
        "chairman": text,
    }


def architect_reply(owner_text: str, table_exists: bool) -> str:
    if table_exists and "new table" in owner_text.lower():
        return "No. The inventory table already exists, so a new table is the wrong preference."
    return "The record does not contradict the preference."


def disagreement(owner_text: str, table_exists: bool) -> dict:
    line = architect_reply(owner_text, table_exists)
    if not line.startswith("No"):
        return {"line": line, "experts": [], "principle": "", "recommendation": ""}
    return {
        "line": line,
        "experts": [
            {"name": "Fowler", "source": "Refactoring Databases, split tables only for a new fact"},
            {"name": "PostgreSQL", "source": "ALTER TABLE keeps the existing rows"},
            {"name": "inventory_items", "source": "horsegpt.inventory_items"},
        ],
        "principle": "Reuse the table that already holds the rows.",
        "recommendation": "Add the missing column. One yes keeps the existing table.",
    }
