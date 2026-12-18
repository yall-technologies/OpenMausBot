"""The planner reads the starter kit first. A lesson records a kit update."""

import json
from pathlib import Path

from orchestrator.db.wave7_store import add_lesson

ROOT = Path(__file__).resolve().parents[1]
STARTER = ROOT / "control" / "starter.json"


def load(path: Path | None = None) -> dict:
    return json.loads((path or STARTER).read_text())


def reuse_search(goal: str, path: Path | None = None) -> list[str]:
    kit = load(path)
    found = [kit["id"]]
    if "table" in goal:
        found.append("tables")
    return found


def lesson(conn, text: str, at: str) -> str:
    return add_lesson(conn, text, at)
