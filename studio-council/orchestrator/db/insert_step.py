"""Insert one step_runs row."""

import sqlite3


def insert_step(conn: sqlite3.Connection, row_id: str, workspace: str, item_id: str, step: int, status: str, proof_ref: str | None, started_at: str) -> None:
    if status not in {"done", "failed", "skipped", "out_of_order"}:
        raise ValueError(status)
    if not workspace or not item_id or not started_at:
        raise ValueError("a step needs a workspace, an item, and a time")
    conn.execute(
        "INSERT INTO step_runs (id, workspace, item_id, step, status, proof_ref, started_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row_id, workspace, item_id, step, status, proof_ref, started_at),
    )
