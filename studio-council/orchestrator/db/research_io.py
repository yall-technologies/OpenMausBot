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


def insert_research_memory(conn: sqlite3.Connection, title: str, body: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        """
        INSERT INTO organizational_memory (id, kind, title, body, trust, uses, created_at)
        VALUES (?, 'research', ?, ?, 'unproven', 0, ?)
        """,
        (row_id, title, body, created_at),
    )
    return row_id
