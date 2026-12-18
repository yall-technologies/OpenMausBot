"""Read the statuses recorded for one item."""

import sqlite3

from orchestrator.db.cell import cell


def step_statuses(conn: sqlite3.Connection, item_id: str) -> list[str]:
    if not item_id:
        raise ValueError("statuses need an item")
    rows = conn.execute("SELECT status FROM step_runs WHERE item_id = ? ORDER BY step, started_at", (item_id,)).fetchall()
    return [cell(row, "status", 0) for row in rows]
