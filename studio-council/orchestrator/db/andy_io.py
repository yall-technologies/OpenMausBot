"""Rows Andy's packet is built from."""

import sqlite3

from orchestrator.db.ids import new_id


def workspace_row(conn: sqlite3.Connection, slug: str):
    return conn.execute(
        "SELECT slug, title, summary, state, path, branch FROM workspaces WHERE slug = ?",
        (slug,),
    ).fetchone()


def top_lessons(conn: sqlite3.Connection, limit: int = 5) -> list:
    return conn.execute(
        """
        SELECT id, title, body, uses FROM organizational_memory
        WHERE trust IS NULL OR trust != 'quarantined'
        ORDER BY uses DESC, created_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def councils_for(conn: sqlite3.Connection, workspace: str) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT council FROM plan_nodes WHERE workspace = ? AND council IS NOT NULL ORDER BY council",
        (workspace,),
    ).fetchall()
    return [row[0] for row in rows]


def insert_lesson(conn: sqlite3.Connection, title: str, body: str, uses: int, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        """
        INSERT INTO organizational_memory (
          id, kind, title, body, trust, uses, created_at
        ) VALUES (?, 'lesson', ?, ?, 'unproven', ?, ?)
        """,
        (row_id, title, body, uses, created_at),
    )
    return row_id


def insert_intent(conn: sqlite3.Connection, inbox_id: str, body_json: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO intents (id, inbox_id, body_json, created_at) VALUES (?, ?, ?, ?)",
        (row_id, inbox_id, body_json, created_at),
    )
    return row_id
