"""Which reference-app directories exist on disk, stored as an engineering brief."""

import json
from pathlib import Path

from orchestrator.db.release_store import write_brief

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "control" / "reference_app.json"


def engineering_brief(conn, goal: str, root: Path, at: str, path: Path | None = None) -> dict:
    reference = json.loads((path or REFERENCE).read_text())
    present = []
    missing = []
    for rel in reference["paths"]:
        if (root / rel).is_dir():
            present.append(rel)
        else:
            missing.append(rel)
    write_brief(conn, goal, json.dumps(present), json.dumps(missing), at)
    return {"goal": goal, "reuse": present, "missing": missing}
