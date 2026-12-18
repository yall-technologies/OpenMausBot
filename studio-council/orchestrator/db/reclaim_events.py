"""Return claimed events whose lease has expired to the queue."""

import sqlite3


def reclaim_events(conn: sqlite3.Connection, now: str) -> int:
    if not now:
        raise ValueError("reclaim needs the time")
    before = conn.total_changes
    conn.execute(
        "UPDATE events SET state = 'queued', claimed_by = NULL, lease_until = NULL WHERE state = 'claimed' AND lease_until < ?",
        (now,),
    )
    return conn.total_changes - before
