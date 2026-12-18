"""Return the file path of the open tracker database."""

import sqlite3

from orchestrator.db.cell import cell


def database_file(conn: sqlite3.Connection) -> str:
    rows = conn.execute("PRAGMA database_list").fetchall()
    if not rows:
        return ""
    return cell(rows[0], "file", 2) or ""
