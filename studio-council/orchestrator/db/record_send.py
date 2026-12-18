"""Store one successful send so a retry does not start a second thread."""

import sqlite3

from orchestrator.db.lookup_send import lookup_send


def record_send(conn: sqlite3.Connection, send_id: str, thread_id: str, exit_code: int, stderr: str, finished_at: str) -> None:
    if not send_id or not thread_id or not finished_at:
        raise ValueError("a send record needs an id, a thread, and a time")
    try:
        conn.execute(
            "INSERT INTO omb_sends (send_id, thread_id, exit_code, stderr, finished_at) VALUES (?, ?, ?, ?, ?)",
            (send_id, thread_id, exit_code, stderr[-4000:], finished_at),
        )
    except sqlite3.IntegrityError:
        if lookup_send(conn, send_id) != thread_id:
            raise
