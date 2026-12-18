"""Write the events row that starts one turn."""

import sqlite3


def start_turn(conn: sqlite3.Connection, event_id: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO events (id, kind, created_at) VALUES (?, 'status', ?)",
        (event_id, created_at),
    )
