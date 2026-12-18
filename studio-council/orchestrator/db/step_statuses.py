"""Read the statuses recorded for one item."""

import sqlite3

from orchestrator.db.cell import cell


def previous_status(conn: sqlite3.Connection, item_id: str, step: int):
    row = conn.execute(
        "SELECT status FROM step_runs WHERE item_id = ? AND step = ? ORDER BY started_at DESC LIMIT 1",
        (item_id, step),
    ).fetchone()
    return None if row is None else cell(row, "status", 0)


def started_steps(conn: sqlite3.Connection, item_id: str) -> set[int]:
    return {cell(row, "step", 0) for row in conn.execute("SELECT step FROM step_runs WHERE item_id = ?", (item_id,))}


def step_statuses(conn: sqlite3.Connection, item_id: str) -> list[str]:
    if not item_id:
        raise ValueError("statuses need an item")
    rows = conn.execute("SELECT status FROM step_runs WHERE item_id = ? ORDER BY step, started_at", (item_id,)).fetchall()
    return [cell(row, "status", 0) for row in rows]
