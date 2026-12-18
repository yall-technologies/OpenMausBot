"""Read every many-target phrase and one target it names."""

import sqlite3

from orchestrator.db.cell import cell


def list_term_targets(conn: sqlite3.Connection) -> list[tuple]:
    rows = conn.execute("SELECT heard, target FROM owner_term_targets ORDER BY heard, target").fetchall()
    return [(cell(row, "heard", 0), cell(row, "target", 1)) for row in rows]
