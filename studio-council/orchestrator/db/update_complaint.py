"""Increase the times a complaint was said."""

import sqlite3


def update_complaint(conn: sqlite3.Connection, row_id: str, times_said: int, status: str, said_at: str) -> None:
    if status not in {"open", "fix_on_trial", "fixed", "recurred"}:
        raise ValueError(status)
    if times_said < 1 or not said_at:
        raise ValueError("a complaint update needs a count and a time")
    updated = conn.execute(
        "UPDATE complaints SET times_said = ?, status = ?, last_said_at = ? WHERE id = ?",
        (times_said, status, said_at, row_id),
    )
    if updated.rowcount != 1:
        raise LookupError(row_id)
