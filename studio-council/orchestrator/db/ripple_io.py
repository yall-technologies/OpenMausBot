"""Count the copied council ripple edges."""

import sqlite3


def count_edges(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM ripple_edges").fetchone()[0]


def pair(conn: sqlite3.Connection, source_seat: int, affected_seat: int):
    return conn.execute(
        "SELECT effect, metric FROM ripple_edges WHERE source_seat = ? AND affected_seat = ?",
        (source_seat, affected_seat),
    ).fetchone()
