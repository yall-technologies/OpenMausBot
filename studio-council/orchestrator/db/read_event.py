"""Read the event fields the daemon sends."""

import sqlite3

from orchestrator.db.cell import cell


def read_event(conn: sqlite3.Connection, event_id: str) -> dict:
    row = conn.execute(
        "SELECT id, thread_id, state, kind, workspace, milestone, payload_path, attempt, target_bot FROM events WHERE id = ?",
        (event_id,),
    ).fetchone()
    if row is None:
        raise LookupError(event_id)
    return {
        "id": cell(row, "id", 0),
        "thread_id": cell(row, "thread_id", 1),
        "state": cell(row, "state", 2),
        "kind": cell(row, "kind", 3),
        "workspace": cell(row, "workspace", 4),
        "milestone": cell(row, "milestone", 5),
        "payload_path": cell(row, "payload_path", 6),
        "attempt": cell(row, "attempt", 7),
        "target_bot": cell(row, "target_bot", 8),
    }
