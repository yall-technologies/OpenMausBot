"""Pushback rows: replies, objections, and locks."""

import sqlite3

from orchestrator.db.ids import new_id


def ensure_milestone(conn: sqlite3.Connection, milestone: str, workspace: str) -> None:
    if conn.execute("SELECT 1 FROM milestones WHERE id = ?", (milestone,)).fetchone():
        return
    seq = conn.execute(
        "SELECT COALESCE(MAX(seq), 0) + 1 FROM milestones WHERE workspace = ?",
        (workspace,),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, ?, ?, ?)",
        (milestone, workspace, seq, milestone),
    )


def insert_reply(conn: sqlite3.Connection, role: str, body_json: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO council_replies (id, role, body_json, created_at) VALUES (?, ?, ?, ?)",
        (row_id, role, body_json, created_at),
    )
    return row_id


def insert_note(conn: sqlite3.Connection, milestone: str, claim: str, blocks: int, created_at: str) -> None:
    conn.execute(
        "INSERT INTO objection_notes (id, milestone, claim, blocks, created_at) VALUES (?, ?, ?, ?, ?)",
        (new_id(), milestone, claim, blocks, created_at),
    )


def insert_check(conn: sqlite3.Connection, milestone: str, claim: str, test_file: str, command: str, digest: str) -> None:
    conn.execute(
        "INSERT INTO checks (id, milestone, kind, raised_by, claim, test_file, command, sha256) VALUES (?, ?, 'objection', 'architect', ?, ?, ?, ?)",
        (new_id(), milestone, claim, test_file, command, digest),
    )


def lock_test(conn: sqlite3.Connection, milestone: str, path: str, digest: str) -> None:
    conn.execute(
        "INSERT INTO locked_tests (milestone, path, sha256) VALUES (?, ?, ?) ON CONFLICT(milestone, path) DO UPDATE SET sha256 = excluded.sha256",
        (milestone, path, digest),
    )


def locked_hash(conn: sqlite3.Connection, milestone: str, path: str):
    return conn.execute(
        "SELECT sha256 FROM locked_tests WHERE milestone = ? AND path = ?",
        (milestone, path),
    ).fetchone()


def set_state(conn: sqlite3.Connection, milestone: str, state: str) -> None:
    conn.execute("UPDATE milestones SET state = ? WHERE id = ?", (state, milestone))


def state_of(conn: sqlite3.Connection, milestone: str):
    return conn.execute("SELECT state FROM milestones WHERE id = ?", (milestone,)).fetchone()


def insert_override(conn: sqlite3.Connection, owner_words: str, council_case: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO owner_overrides (id, owner_words, council_case, created_at) VALUES (?, ?, ?, ?)",
        (row_id, owner_words, council_case, created_at),
    )
    return row_id
