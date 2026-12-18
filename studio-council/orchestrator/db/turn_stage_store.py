"""Store one validated stage. A stored stage is not run again."""

import sqlite3

from orchestrator.db.cell import cell


def read_stage(conn: sqlite3.Connection, turn_id: str, stage: int, seat: str):
    row = conn.execute(
        "SELECT output, state, model, substitute_for, tries FROM turn_stages WHERE turn_id = ? AND stage = ? AND seat = ?",
        (turn_id, stage, seat),
    ).fetchone()
    if row is None:
        return None
    return {
        "output": cell(row, "output", 0),
        "state": cell(row, "state", 1),
        "model": cell(row, "model", 2),
        "substitute_for": cell(row, "substitute_for", 3),
        "tries": cell(row, "tries", 4),
    }


def write_stage(conn: sqlite3.Connection, turn_id: str, stage: int, seat: str, model: str, output: str, state: str, substitute_for: str | None, tries: int) -> None:
    if state not in {"running", "valid", "failed"}:
        raise ValueError(state)
    conn.execute(
        "INSERT INTO turn_stages (turn_id, stage, seat, model, substitute_for, output, state, tries) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (turn_id, stage, seat, model, substitute_for, output, state, tries),
    )


def count_stages(conn: sqlite3.Connection, turn_id: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM turn_stages WHERE turn_id = ?", (turn_id,)).fetchone()[0]
