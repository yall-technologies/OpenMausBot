"""Return the thread already stored for a send id."""

import sqlite3

from orchestrator.db.cell import cell


def lookup_send(conn: sqlite3.Connection, send_id: str) -> str | None:
    if not send_id:
        raise ValueError("lookup needs a send id")
    row = conn.execute("SELECT thread_id FROM omb_sends WHERE send_id = ?", (send_id,)).fetchone()
    return cell(row, "thread_id", 0)
