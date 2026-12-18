"""Keep a test case as a tracker row and as a plain file."""

import hashlib
from pathlib import Path

from orchestrator.db.improve_io import case_by_id, insert_case


def keep(conn, case_id: str, folder: Path, body: str, now: str) -> dict:
    path = folder / f"{case_id}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    insert_case(
        conn, case_id=case_id, born_from=case_id, role="engineering",
        file=str(path), sha256=hashlib.sha256(body.encode()).hexdigest(), held_out=0, now=now,
    )
    row = case_by_id(conn, case_id)
    if row is None or not path.is_file():
        raise ValueError("a case lives as a row and as a plain file")
    return {"id": case_id, "file": str(path), "text": path.read_text()}
