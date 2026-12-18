"""Read and write one council desk. The rows are the only memory."""

import json
import sqlite3

from orchestrator.db.cell import cell

PROGRESS = ("done", "looping", "moving", "next_who", "tell_them")
FILINGS = ("decision", "promise", "lesson", "next_owner")
REFUSED = {"decision", "plan", "review", "priority", "deploy"}


def open_nodes(conn: sqlite3.Connection, council: str) -> list[dict]:
    rows = conn.execute(
        "SELECT node_id, body FROM desk_ledger WHERE council = ? AND kind = 'task' ORDER BY node_id",
        (council,),
    ).fetchall()
    return [{"node_id": cell(row, "node_id", 0), "body": cell(row, "body", 1)} for row in rows]


def write_progress(conn: sqlite3.Connection, council: str, node_id: str, answers: dict, updated_at: str) -> None:
    if tuple(answers) != PROGRESS and set(answers) != set(PROGRESS):
        raise ValueError("progress needs the five answers")
    conn.execute(
        "INSERT INTO desk_ledger (council, node_id, kind, body, updated_at) VALUES (?, ?, 'progress', ?, ?) ON CONFLICT (council, node_id, kind) DO UPDATE SET body = excluded.body, updated_at = excluded.updated_at",
        (council, node_id, json.dumps(answers), updated_at),
    )


def read_progress(conn: sqlite3.Connection, council: str) -> list[dict]:
    rows = conn.execute(
        "SELECT body FROM desk_ledger WHERE council = ? AND kind = 'progress' ORDER BY node_id",
        (council,),
    ).fetchall()
    return [json.loads(cell(row, "body", 0)) for row in rows]


def file_result(conn: sqlite3.Connection, council: str, result: dict) -> None:
    for kind in FILINGS:
        if kind not in result:
            raise ValueError(f"missing {kind}")
        conn.execute(
            "INSERT INTO desk_filings (id, council, kind, body) VALUES (?, ?, ?, ?)",
            (f"{council}-{kind}", council, kind, result[kind]),
        )


def refuse_decision(kind: str) -> None:
    if kind in REFUSED:
        raise PermissionError(f"a desk does not {kind}")
