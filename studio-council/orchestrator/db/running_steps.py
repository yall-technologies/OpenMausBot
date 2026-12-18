"""Read step rows that are still open for one item."""

import sqlite3

from orchestrator.db.cell import cell


def running_steps(conn: sqlite3.Connection, item_id: str) -> list[tuple]:
    if not item_id:
        raise ValueError("running steps need an item")
    rows = conn.execute(
        "SELECT step, status FROM step_runs WHERE item_id = ? AND status != 'done' ORDER BY step",
        (item_id,),
    ).fetchall()
    return [(cell(row, "step", 0), cell(row, "status", 1)) for row in rows]
