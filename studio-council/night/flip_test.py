"""One flip check for the night run and for RS-6."""

from orchestrator.db.dispatch_io import insert_cause
from orchestrator.db.tx import transaction


def run_flip(conn, question: str, framed: str, opposite: str) -> dict:
    flipped = framed.strip() != opposite.strip()
    if not flipped:
        return {"flipped": False, "id": ""}
    with transaction(conn):
        row_id = insert_cause(conn, question, framed, opposite, "2026-12-18T00:00:00Z")
    return {"flipped": True, "id": row_id, "root_cause": question}


def rs6(conn, question: str, framed: str, opposite: str) -> dict:
    return run_flip(conn, question, framed, opposite)
