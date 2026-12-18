"""Session tokens. An unknown or expired token is refused."""

import sqlite3

from orchestrator.db.unit import rows


def issue(conn: sqlite3.Connection, token: str, expires_at: str) -> None:
    conn.execute(
        "INSERT INTO sessions (token, expires_at) VALUES (?, ?) ON CONFLICT(token) DO UPDATE SET expires_at = excluded.expires_at",
        (token, expires_at),
    )


def status(conn: sqlite3.Connection, token: str, now: str) -> str:
    found = rows(conn, "SELECT expires_at FROM sessions WHERE token = ?", (token,))
    if not found:
        return "invalid"
    if found[0]["expires_at"] <= now:
        return "expired"
    return "ok"
