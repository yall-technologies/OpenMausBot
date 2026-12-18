"""Match specialists, block an unsigned one, and refuse a shrinking list."""

import json
from collections import Counter

from orchestrator.paths import ROOT


class SpecialistError(ValueError):
    """A specialist rule refused the change."""


def load() -> list[dict]:
    return json.loads((ROOT / "control" / "specialists.json").read_text())["rows"]


def match(text: str, stage: int, rows: list[dict] | None = None) -> list[dict]:
    rows = load() if rows is None else rows
    lowered = text.lower()
    hits = []
    for row in rows:
        if row["status"] == "archived" or row["stage"] > stage:
            continue
        if any(trigger.lower() in lowered for trigger in row["triggers"]):
            hits.append(row)
    return hits


def require_verdicts(hits: list[dict], verdicts: dict[str, str]) -> None:
    missing = [row["id"] for row in hits if row["id"] not in verdicts]
    if missing:
        raise SpecialistError(f"blocks push: {missing[0]}")


def one_proposal(playbooks: list[dict]) -> dict | None:
    counts = Counter(row["blames"] for row in playbooks)
    for area, count in counts.items():
        if count >= 3:
            return {"area": area, "proposals": 1, "test": f"the {area} check exits 0"}
    return None


def fail_within_five(row: dict, uses: int) -> dict:
    if uses > 5:
        return {"row": row, "report": "", "archive": None}
    updated = dict(row)
    updated["status"] = "archived"
    return {
        "row": updated,
        "report": f"{row['id']} failed within {uses} uses and was archived",
        "archive": {"id": row["id"], "what": row["name"], "source": "specialists.json", "record": row},
    }


def shrinks(before: list[dict], after: list[dict]) -> bool:
    return not {row["id"] for row in before} <= {row["id"] for row in after}
