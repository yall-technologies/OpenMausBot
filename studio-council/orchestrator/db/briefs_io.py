"""Insert and read brief rows."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_brief(conn: sqlite3.Connection, milestone: str, role: str, body: str, digest: str, memory_ids: str, created_at: str, workspace: str = "") -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO briefs (id, workspace, milestone, role, body, hash, memory_ids, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, workspace, milestone, role, body, digest, memory_ids, created_at),
    )
    return row_id


def briefs_for(conn: sqlite3.Connection, milestone: str) -> list[tuple]:
    return conn.execute(
        "SELECT id, role, hash, memory_ids, body FROM briefs WHERE milestone = ?",
        (milestone,),
    ).fetchall()
