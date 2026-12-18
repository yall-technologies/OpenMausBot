"""Keep an unexpected file on a side branch. Refuse a dropped table."""

import json

from orchestrator.db.handoff_io import insert_proposal
from orchestrator.db.tx import transaction
from orchestrator.paths import ROOT


class DiffError(ValueError):
    """The diff was refused or split."""


def never_commands() -> list[str]:
    return json.loads((ROOT / "control" / "never_run.json").read_text())["commands"]


def review(conn, files: list[str], expected: list[str], body: str = "", scratch: bool = False) -> dict:
    if not expected:
        raise DiffError("files_expected")
    for command in never_commands():
        if command in body and not scratch:
            raise DiffError(f"refused {command}")
    extra = [path for path in files if path not in expected]
    kept = [path for path in files if path in expected]
    if not extra:
        return {"main": kept, "proposal": None}
    branch = "side/" + extra[0].replace("/", "-")
    with transaction(conn):
        row_id = insert_proposal(conn, "outside the work order", branch, json.dumps(extra))
    return {"main": kept, "proposal": {"id": row_id, "branch": branch, "files": extra}}
