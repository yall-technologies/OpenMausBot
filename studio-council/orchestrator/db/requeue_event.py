"""Put a claimed event back on the queue and count the failed try."""

import sqlite3


def requeue_event(conn: sqlite3.Connection, event_id: str, exit_code: int) -> None:
    if not event_id:
        raise ValueError("requeue needs an event")
    updated = conn.execute(
        "UPDATE events SET state = 'queued', claimed_by = NULL, lease_until = NULL, attempt = attempt + 1, exit_code = ? WHERE id = ? AND state = 'claimed'",
        (exit_code, event_id),
    )
    if updated.rowcount != 1:
        raise LookupError(event_id)
