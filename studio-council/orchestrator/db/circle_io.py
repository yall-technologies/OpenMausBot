"""Write one step of the item circle."""

import sqlite3

from orchestrator.db.cell import cell


def insert_inbox(conn, row_id: str, text: str, source: str, workspace: str) -> None:
    if not source.strip():
        raise ValueError("source not empty")
    conn.execute(
        "INSERT INTO inbox_items (id, kind, text, workspace, source_message_ids) VALUES (?, 'task', ?, ?, ?)",
        (row_id, text, workspace, source),
    )


def insert_decision(conn, row_id: str, question: str, council: str, position: str, chain: str, reason_no: str, logged_at: str) -> None:
    conn.execute(
        "INSERT INTO decision_log (id, question, options_json, seats_for, chain, decision, reasons_for_no, logged_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, question, position, council, chain, position, reason_no, logged_at),
    )


def councils_stored(conn, question: str) -> set[str]:
    rows = conn.execute("SELECT seats_for FROM decision_log WHERE question = ?", (question,)).fetchall()
    return {cell(row, "seats_for", 0) for row in rows}


def insert_review(conn, row_id: str, milestone: str, reviewer: str, worker: str, verdict: str, reasons: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO reviews (id, milestone, attempt, reviewer, worker, verdict, reasons_json, created_at)"
        " VALUES (?, ?, 1, ?, ?, ?, ?, ?)",
        (row_id, milestone, reviewer, worker, verdict, reasons, created_at),
    )


def insert_objection(conn, row_id: str, milestone: str, claim: str, command: str, result: str) -> None:
    conn.execute(
        "INSERT INTO checks (id, milestone, kind, raised_by, claim, command, last_result) VALUES (?, ?, 'objection', 'qa-release', ?, ?, ?)",
        (row_id, milestone, claim, command, result),
    )


def objections_pass(conn, milestone: str) -> bool:
    rows = conn.execute(
        "SELECT last_result FROM checks WHERE milestone = ? AND kind = 'objection'",
        (milestone,),
    ).fetchall()
    return all(cell(row, "last_result", 0) == "pass" for row in rows)


def open_incidents(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM incidents WHERE closed_at IS NULL").fetchone()[0]
