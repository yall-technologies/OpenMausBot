"""Problem rows written by the splitter."""

import sqlite3

from orchestrator.db.ids import new_id


def add_problem(conn: sqlite3.Connection, claim: str, area: str, created_at: str) -> dict:
    row = conn.execute(
        "SELECT id, times FROM problem_rows WHERE claim = ? AND area = ?",
        (claim, area),
    ).fetchone()
    if row is None:
        row_id = new_id()
        conn.execute(
            "INSERT INTO problem_rows (id, claim, area, times, created_at) VALUES (?, ?, ?, 1, ?)",
            (row_id, claim, area, created_at),
        )
        return {"id": row_id, "times": 1}
    times = row["times"] + 1
    conn.execute("UPDATE problem_rows SET times = ? WHERE id = ?", (times, row["id"]))
    return {"id": row["id"], "times": times}


def add_fix(conn: sqlite3.Connection, problem_id: str, proposal: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO fix_proposals (id, problem_id, proposal, created_at) VALUES (?, ?, ?, ?)",
        (row_id, problem_id, proposal, created_at),
    )
    return row_id
