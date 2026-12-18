"""Kill switch: set paused so the daemon claims nothing."""

import sqlite3

from orchestrator.db.controls_io import is_paused, set_paused


def pause(conn: sqlite3.Connection) -> None:
    set_paused(conn, 1)


def resume(conn: sqlite3.Connection) -> None:
    set_paused(conn, 0)


def claim(conn: sqlite3.Connection, queued: list[str]) -> list[str]:
    if is_paused(conn):
        return []
    return list(queued)
