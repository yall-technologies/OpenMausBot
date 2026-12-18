"""Read the office status view."""

import sqlite3


def office_row(conn: sqlite3.Connection, workspace: str):
    return conn.execute(
        "SELECT milestone, last_proof, p80_finish FROM v_office_status WHERE workspace = ?",
        (workspace,),
    ).fetchone()
