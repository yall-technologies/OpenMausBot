"""Escalation counts and the one Owner message."""

import sqlite3

from orchestrator.db.ids import new_id


def must_go_to_owner(conn: sqlite3.Connection, workspace: str, milestone: str) -> bool:
    row = conn.execute(
        """
        SELECT
          (SELECT count(*) FROM escalations WHERE workspace = ? AND milestone = ?) >= 3
          OR (SELECT count(*) FROM escalations WHERE workspace = ?) >= 6
        """,
        (workspace, milestone, workspace),
    ).fetchone()
    return bool(row[0])


def insert_escalation(conn: sqlite3.Connection, workspace: str, milestone: str, verdict: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO escalations (id, workspace, milestone, verdict, created_at) VALUES (?, ?, ?, ?, ?)",
        (row_id, workspace, milestone, verdict, created_at),
    )
    return row_id


def notify_owner_once(conn: sqlite3.Connection, workspace: str, milestone: str, body: str, created_at: str) -> int:
    try:
        conn.execute(
            "INSERT INTO owner_messages (id, workspace, milestone, body, created_at) VALUES (?, ?, ?, ?, ?)",
            (new_id(), workspace, milestone, body, created_at),
        )
    except sqlite3.IntegrityError:
        return 0
    return 1


def owner_message_count(conn: sqlite3.Connection, workspace: str, milestone: str) -> int:
    return conn.execute(
        "SELECT count(*) FROM owner_messages WHERE workspace = ? AND milestone = ?",
        (workspace, milestone),
    ).fetchone()[0]
