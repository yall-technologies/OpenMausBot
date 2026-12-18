"""Read the councils still missing a review."""

import sqlite3


def missing_count(conn: sqlite3.Connection, workspace: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM v_coverage_missing WHERE workspace = ?",
        (workspace,),
    ).fetchone()[0]


def refuse_push(conn: sqlite3.Connection, workspace: str) -> None:
    if missing_count(conn, workspace):
        raise PermissionError("push refused while coverage is missing")
