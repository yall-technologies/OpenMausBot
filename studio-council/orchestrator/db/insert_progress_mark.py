"""Write a progress-watch mark. The watch is code, not a model."""

import sqlite3


def insert_progress_mark(conn: sqlite3.Connection, row_id: str, item_id: str, kind: str, body: str, marked_at: str) -> None:
    if kind not in {"interrupt", "checkpoint", "fresh", "expiry"}:
        raise ValueError(kind)
    if not all((row_id, item_id, body, marked_at)):
        raise ValueError("a progress mark needs an item, a body, and a time")
    conn.execute(
        "INSERT INTO progress_marks (id, item_id, kind, body, marked_at) VALUES (?, ?, ?, ?, ?)",
        (row_id, item_id, kind, body, marked_at),
    )
