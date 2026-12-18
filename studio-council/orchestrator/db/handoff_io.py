"""Handoffs, commitments, and work items."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_handoff(conn: sqlite3.Connection, session_id: str, finished: str, proof_ids: str, open_items: str, next_action: str, owner_bot: str, auto: int) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO handoffs (id, session_id, finished, proof_ids, open_items, next_action, owner_bot, auto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, session_id, finished, proof_ids, open_items, next_action, owner_bot, auto),
    )
    return row_id


def handoff_for(conn: sqlite3.Connection, session_id: str):
    return conn.execute(
        "SELECT id, auto, owner_bot, next_action FROM handoffs WHERE session_id = ? ORDER BY id DESC LIMIT 1",
        (session_id,),
    ).fetchone()


def insert_commitment(conn: sqlite3.Connection, what: str, who: str, due_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO commitments (id, what, who, due_at) VALUES (?, ?, ?, ?)",
        (row_id, what, who, due_at),
    )
    return row_id


def raise_overdue(conn: sqlite3.Connection, now: str) -> list:
    rows = conn.execute(
        "SELECT id, what FROM commitments WHERE due_at < ? AND raised = 0",
        (now,),
    ).fetchall()
    for row in rows:
        conn.execute("UPDATE commitments SET raised = 1 WHERE id = ?", (row["id"],))
    return [{"id": row["id"], "what": row["what"]} for row in rows]


def insert_item(conn: sqlite3.Connection, title: str, phase: str, owner_bot: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO work_items (id, title, phase, owner_bot) VALUES (?, ?, ?, ?)",
        (row_id, title, phase, owner_bot),
    )
    return row_id


def insert_proposal(conn: sqlite3.Connection, reason: str, branch: str, files_json: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO proposals (id, reason, branch, files_json) VALUES (?, ?, ?, ?)",
        (row_id, reason, branch, files_json),
    )
    return row_id
