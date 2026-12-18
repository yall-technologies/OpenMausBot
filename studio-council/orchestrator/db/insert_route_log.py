"""Write one route choice before the job starts."""

import sqlite3


def insert_route_log(conn: sqlite3.Connection, row_id: str, event_id: str, decided_at: str, candidates_json: str, picked: str, rule: str, level: int) -> None:
    if not all((row_id, event_id, decided_at, candidates_json, picked, rule)):
        raise ValueError("a route log needs the choice and the time")
    conn.execute(
        "INSERT INTO route_log (id, event_id, decided_at, candidates_json, picked, rule, level) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row_id, event_id, decided_at, candidates_json, picked, rule, level),
    )
