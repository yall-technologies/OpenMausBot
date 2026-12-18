"""Store a research run and any page that was quarantined."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_run(conn: sqlite3.Connection, topic: str, path: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO research_runs (id, topic, limit_minutes, path, created_at) VALUES (?, ?, 20, ?, ?)",
        (row_id, topic, path, created_at),
    )
    return row_id


def insert_quarantine(conn: sqlite3.Connection, run_id: str, url: str, reason: str) -> None:
    conn.execute(
        "INSERT INTO research_quarantine (id, run_id, url, reason) VALUES (?, ?, ?, ?)",
        (new_id(), run_id, url, reason),
    )

