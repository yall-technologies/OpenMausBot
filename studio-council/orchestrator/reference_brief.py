"""The next engineering brief names the reference app paths under reuse."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "control" / "reference_app.json"


def engineering_brief(goal: str, path: Path | None = None) -> dict:
    reference = json.loads((path or REFERENCE).read_text())
    return {"goal": goal, "reuse": list(reference["paths"])}
