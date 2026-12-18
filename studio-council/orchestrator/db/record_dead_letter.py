"""Keep a failed event after its retries are used up."""

import sqlite3


def record_dead_letter(conn: sqlite3.Connection, event_id: str, reason: str, exit_code: int, recorded_at: str) -> None:
    if not event_id or not reason or not recorded_at:
        raise ValueError("a dead letter needs an event, a reason, and a time")
    conn.execute(
        "INSERT INTO dead_letters (event_id, reason, exit_code, recorded_at) VALUES (?, ?, ?, ?) ON CONFLICT (event_id) DO UPDATE SET reason = excluded.reason, exit_code = excluded.exit_code, recorded_at = excluded.recorded_at",
        (event_id, reason[-4000:], exit_code, recorded_at),
    )
