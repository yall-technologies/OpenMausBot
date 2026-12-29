"""Claim the oldest queued event unless the board is paused."""

import sqlite3

from orchestrator.db.cell import cell


def claim_event(conn: sqlite3.Connection, me: str, now: str, lease_until: str, payload_only: bool = False) -> str | None:
    if not me or not now or not lease_until:
        raise ValueError("claim needs the worker, the time, and the lease")
    paused = conn.execute("SELECT value FROM system_controls WHERE key = 'paused'").fetchone()
    if cell(paused, "value", 0) == "1":
        return None
    row = conn.execute(
        "SELECT id FROM events WHERE state = 'queued' AND (? = 0 OR payload_path IS NOT NULL) ORDER BY created_at, id LIMIT 1",
        (int(payload_only),),
    ).fetchone()
    if row is None:
        return None
    event_id = cell(row, "id", 0)
    updated = conn.execute(
        "UPDATE events SET state = 'claimed', claimed_by = ?, lease_until = ? WHERE id = ? AND state = 'queued'",
        (me, lease_until, event_id),
    )
    if updated.rowcount != 1:
        return None
    return event_id
