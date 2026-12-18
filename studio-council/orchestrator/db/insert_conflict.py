"""Record a spec contradiction and route it to Andy."""

import sqlite3


def insert_conflict(conn: sqlite3.Connection, row_id: str, spec_line: str, test_line: str) -> None:
    if not row_id or not spec_line or not test_line:
        raise ValueError("a conflict needs both lines")
    if spec_line.strip() == test_line.strip():
        raise ValueError("the lines do not conflict")
    conn.execute(
        "INSERT INTO spec_conflicts (id, spec_line, test_line, routed_to) VALUES (?, ?, ?, 'andy')",
        (row_id, spec_line.strip(), test_line.strip()),
    )
