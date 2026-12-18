"""Extend the lease on an event this process still owns."""

import sqlite3


def heartbeat(conn: sqlite3.Connection, event_id: str, lease_until: str) -> None:
    if not event_id or not lease_until:
        raise ValueError("heartbeat needs an event and a lease")
    updated = conn.execute(
        "UPDATE events SET lease_until = ? WHERE id = ? AND state = 'claimed'",
        (lease_until, event_id),
    )
    if updated.rowcount != 1:
        raise LookupError(event_id)
