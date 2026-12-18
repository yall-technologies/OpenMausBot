"""Write one daily health row."""

import sqlite3


def save_day(conn: sqlite3.Connection, day: str, verdict: str, body: str, created_at: str) -> None:
    if verdict not in {"GREEN", "YELLOW", "RED"}:
        raise ValueError(verdict)
    if not body:
        raise ValueError("a daily row needs a body")
    conn.execute(
        "INSERT INTO daily_health (day, verdict, body, created_at) VALUES (?, ?, ?, ?)",
        (day, verdict, body, created_at),
    )
