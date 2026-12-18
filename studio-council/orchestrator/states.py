"""Claim one queued event. A paused board claims nothing. A dead lease returns to the queue."""

import sqlite3


def claim(conn: sqlite3.Connection, me: str, now: str, lease_until: str) -> str | None:
    paused = conn.execute("SELECT value FROM system_controls WHERE key = 'paused'").fetchone()
    if paused and paused[0] == "1":
        return None
    row = conn.execute(
        "SELECT id FROM events WHERE state = 'queued' ORDER BY created_at LIMIT 1"
    ).fetchone()
    if not row:
        return None
    conn.execute(
        "UPDATE events SET state = 'claimed', claimed_by = ?, lease_until = ? WHERE id = ? AND state = 'queued'",
        (me, lease_until, row[0]),
    )
    return row[0]


def reclaim(conn: sqlite3.Connection, now: str) -> int:
    before = conn.total_changes
    conn.execute(
        "UPDATE events SET state = 'queued', claimed_by = NULL, lease_until = NULL WHERE state = 'claimed' AND lease_until < ?",
        (now,),
    )
    return conn.total_changes - before
