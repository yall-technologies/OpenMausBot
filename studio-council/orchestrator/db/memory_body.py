"""Find a memory row by the words it still carries, and archive it."""

import sqlite3

from orchestrator.db.cell import cell


def hits(conn: sqlite3.Connection, needle: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, body, trust FROM organizational_memory WHERE instr(body, ?) > 0",
        (needle,),
    ).fetchall()
    return [{"id": cell(row, "id", 0), "body": cell(row, "body", 1), "trust": cell(row, "trust", 2)} for row in rows]


def archive(conn: sqlite3.Connection, row_id: str) -> None:
    updated = conn.execute(
        "UPDATE organizational_memory SET trust = 'superseded' WHERE id = ?",
        (row_id,),
    )
    if updated.rowcount != 1:
        raise LookupError(row_id)
