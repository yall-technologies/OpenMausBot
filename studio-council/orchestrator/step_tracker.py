"""Write one step_runs row when a step changes. No model call."""

import sqlite3

from orchestrator.db.ids import new_id


def record(conn: sqlite3.Connection, workspace: str, item_id: str, step: int, status: str, started_at: str, proof_ref: str | None = None) -> None:
    conn.execute(
        "INSERT INTO step_runs (id, workspace, item_id, step, status, proof_ref, started_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (new_id(), workspace, item_id, step, status, proof_ref, started_at),
    )


def compliance(conn: sqlite3.Connection, item_id: str) -> float:
    rows = conn.execute("SELECT status FROM step_runs WHERE item_id = ?", (item_id,)).fetchall()
    if not rows:
        return 0.0
    done = sum(1 for (status,) in rows if status == "done")
    return done / len(rows)
