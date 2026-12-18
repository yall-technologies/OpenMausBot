"""Record the outcome of one send without deleting the event."""

import sqlite3


def finish_event(conn: sqlite3.Connection, event_id: str, state: str, thread_id: str | None, exit_code: int, finished_at: str) -> None:
    if state not in {"done", "failed", "queued"}:
        raise ValueError(state)
    if not finished_at:
        raise ValueError("finish needs a time")
    updated = conn.execute(
        "UPDATE events SET state = ?, thread_id = COALESCE(?, thread_id), exit_code = ?, finished_at = ? WHERE id = ?",
        (state, thread_id, exit_code, finished_at, event_id),
    )
    if updated.rowcount != 1:
        raise LookupError(event_id)
