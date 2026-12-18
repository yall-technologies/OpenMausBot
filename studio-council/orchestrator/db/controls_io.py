"""Read and write the pause flag."""

import sqlite3


def ensure_control(conn: sqlite3.Connection) -> None:
    conn.execute("INSERT INTO system_controls (id, paused) VALUES (1, 0) ON CONFLICT(id) DO NOTHING")


def set_paused(conn: sqlite3.Connection, paused: int) -> None:
    conn.execute("UPDATE system_controls SET paused = ? WHERE id = 1", (paused,))


def is_paused(conn: sqlite3.Connection) -> bool:
    return bool(conn.execute("SELECT paused FROM system_controls WHERE id = 1").fetchone()[0])
