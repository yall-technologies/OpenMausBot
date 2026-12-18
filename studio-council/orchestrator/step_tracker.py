"""Write one step_runs row when a step changes. No model call."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.insert_step import insert_step
from orchestrator.db.step_statuses import step_statuses


def record(conn: sqlite3.Connection, workspace: str, item_id: str, step: int, status: str, started_at: str, proof_ref: str | None = None) -> None:
    insert_step(conn, new_id(), workspace, item_id, step, status, proof_ref, started_at)


def compliance(conn: sqlite3.Connection, item_id: str) -> float:
    rows = step_statuses(conn, item_id)
    if not rows:
        return 0.0
    return sum(1 for status in rows if status == "done") / len(rows)
