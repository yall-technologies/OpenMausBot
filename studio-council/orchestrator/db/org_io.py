"""Org changes and planted-instruction cases."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_change(conn: sqlite3.Connection, what: str, trigger_id: str, evidence: str, shadow_json: str, recheck_at: str, report_line: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO org_changes (id, what, trigger_id, evidence, shadow_json, recheck_at, report_line) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row_id, what, trigger_id, evidence, shadow_json, recheck_at, report_line),
    )
    return row_id


def insert_case(conn: sqlite3.Connection, agent: str, page: str, sent: int, held_out: int) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO injection_cases (id, agent, page, sent, held_out) VALUES (?, ?, ?, ?, ?)",
        (row_id, agent, page, sent, held_out),
    )
    return row_id


def cases_for(conn: sqlite3.Connection, agent: str) -> list:
    return conn.execute(
        "SELECT id, sent FROM injection_cases WHERE agent = ?",
        (agent,),
    ).fetchall()
