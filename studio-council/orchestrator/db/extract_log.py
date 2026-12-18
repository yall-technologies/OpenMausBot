"""Record that a message yielded a ledger row or no statement."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_extract(conn: sqlite3.Connection, message_id: str, outcome: str, logged_at: str) -> str:
    if outcome not in {"row", "no_statement"}:
        raise ValueError(outcome)
    row_id = new_id()
    conn.execute(
        "INSERT INTO extract_log (id, message_id, outcome, logged_at) VALUES (?, ?, ?, ?)",
        (row_id, message_id, outcome, logged_at),
    )
    return row_id


def count_outcome(conn: sqlite3.Connection, outcome: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM extract_log WHERE outcome = ?", (outcome,)).fetchone()[0]
