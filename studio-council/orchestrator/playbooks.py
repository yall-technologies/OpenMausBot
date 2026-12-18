"""Playbook lookup before a heal, and a required row before an escalation closes."""

import csv
from pathlib import Path


def load_playbooks(path: Path) -> list[dict]:
    with path.open() as handle:
        return list(csv.DictReader(handle))


def heal_brief(signature: str, playbooks: list[dict]) -> list[str]:
    hits = [row["fix_steps"] for row in playbooks if row["signature"] == signature]
    return hits + ["heal from the failing output"]


def close_escalation(verdict: str, playbook: dict | None) -> None:
    if verdict in ("continue", "change_course") and not playbook:
        raise ValueError("closing without a row is refused")
