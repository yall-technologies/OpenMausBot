"""Weekly upkeep runs and the loop cost view."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def runs_for(conn: sqlite3.Connection, routine_id: str) -> list[dict]:
    return rows(conn, "SELECT * FROM routine_runs WHERE routine_id = ? ORDER BY started_at", (routine_id,))


def add_run(conn: sqlite3.Connection, routine_id: str, started_at: str, result: str, prompt_sha: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO routine_runs (id, routine_id, started_at, result, prompt_sha) VALUES (?, ?, ?, ?, ?)",
        (row_id, routine_id, started_at, result, prompt_sha),
    )
    return row_id


def cost_rows(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT loop_id, runs, seconds, tokens FROM loop_cost ORDER BY loop_id")
