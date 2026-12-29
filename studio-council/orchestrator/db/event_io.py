"""Queue an intake event and keep the result of a sent one."""

import sqlite3


def insert_intake(conn: sqlite3.Connection, event_id: str, bot: str, payload_path: str, payload_sha256: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO events (id, kind, target_bot, payload_path, payload_sha256, state, created_at)"
        " VALUES (?, 'intake', ?, ?, ?, 'queued', ?)",
        (event_id, bot, payload_path, payload_sha256, created_at),
    )


def save_result(conn: sqlite3.Connection, event_id: str, result_path: str) -> None:
    conn.execute("UPDATE events SET result_path = ? WHERE id = ?", (result_path, event_id))


def release_event(conn: sqlite3.Connection, event_id: str) -> None:
    conn.execute(
        "UPDATE events SET state = 'queued', claimed_by = NULL, lease_until = NULL WHERE id = ? AND state = 'claimed'",
        (event_id,),
    )


def event_state(conn: sqlite3.Connection, event_id: str) -> dict:
    row = conn.execute(
        "SELECT e.state, e.thread_id, e.result_path, e.exit_code, d.reason FROM events e"
        " LEFT JOIN dead_letters d ON d.event_id = e.id WHERE e.id = ?",
        (event_id,),
    ).fetchone()
    if row is None:
        raise LookupError(event_id)
    return {"state": row[0], "thread_id": row[1], "result_path": row[2], "exit_code": row[3], "reason": row[4]}
