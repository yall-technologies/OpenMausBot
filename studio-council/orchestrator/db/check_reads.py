"""Reads the standing-loop checks use. SQL stays in this file."""

import sqlite3

from orchestrator.db.unit import rows


def integrity(conn: sqlite3.Connection) -> str:
    found = rows(conn, "PRAGMA integrity_check")
    return found[0]["integrity_check"] if found else "missing"


def unproven_keys(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM key_registry WHERE proves_as IS NULL OR proves_as = ''")
    return int(found[0]["n"])


def broken_runs(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM loop_runs WHERE result = 'broken'")
    return int(found[0]["n"])


def loop_tokens(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COALESCE(SUM(tokens), 0) AS n FROM loop_runs")
    return int(found[0]["n"])


def pending_complaints(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM inbox_items WHERE kind = 'complaint' AND status = 'pending'")
    return int(found[0]["n"])


def open_incidents(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM incidents WHERE closed_at IS NULL")
    return int(found[0]["n"])


def unhandled_reports(conn: sqlite3.Connection) -> int:
    found = rows(
        conn,
        "SELECT COUNT(*) AS n FROM inbound_events WHERE kind = 'report' AND handled_at IS NULL",
    )
    return int(found[0]["n"])
