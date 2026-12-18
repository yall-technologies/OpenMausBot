"""Insert a check-off. Done without a proof id is refused by the table."""

import sqlite3


def insert_checkoff(conn: sqlite3.Connection, row_id: str, status: str, proof_id: str | None) -> None:
    if status not in {"open", "done"}:
        raise ValueError(status)
    if not row_id:
        raise ValueError("a check-off needs an id")
    conn.execute(
        "INSERT INTO checkoffs (id, status, proof_id) VALUES (?, ?, ?)",
        (row_id, status, proof_id),
    )
