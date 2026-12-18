"""Read complaint rows for a match."""

import sqlite3

from orchestrator.db.cell import cell


def list_complaints(conn: sqlite3.Connection) -> list[tuple]:
    rows = conn.execute("SELECT id, words, status, times_said FROM complaints").fetchall()
    return [
        (cell(row, "id", 0), cell(row, "words", 1), cell(row, "status", 2), cell(row, "times_said", 3))
        for row in rows
    ]
