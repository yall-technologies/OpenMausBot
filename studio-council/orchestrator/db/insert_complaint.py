"""Insert the first time a complaint is said."""

import sqlite3


def insert_complaint(conn: sqlite3.Connection, row_id: str, words: str, said_at: str) -> None:
    if not row_id or not words or not said_at:
        raise ValueError("a complaint needs words and a time")
    conn.execute(
        "INSERT INTO complaints (id, words, times_said, last_said_at, status) VALUES (?, ?, 1, ?, 'open')",
        (row_id, words, said_at),
    )
