"""Read and write one state fact."""

import sqlite3

from orchestrator.db.cell import cell


def save_fact(conn: sqlite3.Connection, key: str, value: str, checked_at: str, checked_by: str, ttl_seconds: int) -> None:
    conn.execute(
        "INSERT INTO state_facts (key, value, checked_at, checked_by, ttl_seconds) VALUES (?, ?, ?, ?, ?)"
        " ON CONFLICT(key) DO UPDATE SET value = excluded.value, checked_at = excluded.checked_at,"
        " checked_by = excluded.checked_by, ttl_seconds = excluded.ttl_seconds",
        (key, value, checked_at, checked_by, ttl_seconds),
    )


def read_fact(conn: sqlite3.Connection, key: str) -> dict:
    row = conn.execute(
        "SELECT key, value, checked_at, checked_by, ttl_seconds FROM state_facts WHERE key = ?",
        (key,),
    ).fetchone()
    if row is None:
        raise LookupError(key)
    return {
        "key": cell(row, "key", 0),
        "value": cell(row, "value", 1),
        "checked_at": cell(row, "checked_at", 2),
        "checked_by": cell(row, "checked_by", 3),
        "ttl_seconds": cell(row, "ttl_seconds", 4),
    }
