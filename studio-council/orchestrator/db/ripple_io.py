"""Loaded ripple links. A second load adds nothing."""

import sqlite3


def load_link(conn: sqlite3.Connection, ability: str, idea: str) -> bool:
    before = conn.total_changes
    conn.execute(
        "INSERT INTO ripple_links (ability, idea) VALUES (?, ?) ON CONFLICT(ability, idea) DO NOTHING",
        (ability, idea),
    )
    return conn.total_changes > before


def ideas_for(conn: sqlite3.Connection, ability: str) -> list[str]:
    rows = conn.execute(
        "SELECT idea FROM ripple_links WHERE ability = ? ORDER BY idea",
        (ability,),
    ).fetchall()
    return [row[0] for row in rows]


def abilities(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT DISTINCT ability FROM ripple_links ORDER BY ability").fetchall()
    return [row[0] for row in rows]
