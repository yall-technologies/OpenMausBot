"""Merge overrides, staged release rows, and readiness lines."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def log_override(conn: sqlite3.Connection, item_kind: str, owner_words: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO merge_overrides (id, item_kind, owner_words, at) VALUES (?, ?, ?, ?)",
        (row_id, item_kind, owner_words, at),
    )
    return row_id


def overrides(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM merge_overrides ORDER BY at")


def log_release(conn: sqlite3.Connection, stage: str, bad: int, at: str) -> None:
    conn.execute(
        "INSERT INTO release_runs (id, stage, bad, at) VALUES (?, ?, ?, ?)",
        (new_id(), stage, bad, at),
    )


def releases(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM release_runs ORDER BY rowid")


def log_readiness(conn: sqlite3.Connection, line: str, passed: int, at: str) -> None:
    conn.execute(
        "INSERT INTO readiness_runs (id, line, passed, at) VALUES (?, ?, ?, ?)",
        (new_id(), line, passed, at),
    )
