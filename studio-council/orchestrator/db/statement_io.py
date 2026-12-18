"""Owner statements and guessed terms."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_statement(conn: sqlite3.Connection, said_at: str, body: str, locked: int) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO statements (id, said_at, body, locked) VALUES (?, ?, ?, ?)",
        (row_id, said_at, body, locked),
    )
    return row_id


def load_statement(conn: sqlite3.Connection, row_id: str):
    return conn.execute(
        "SELECT id, said_at, body, locked, replaced_by, gear2 FROM statements WHERE id = ?",
        (row_id,),
    ).fetchone()


def mark_replaced(conn: sqlite3.Connection, old_id: str, new_id: str, gear2: str) -> None:
    conn.execute(
        "UPDATE statements SET replaced_by = ?, gear2 = ? WHERE id = ?",
        (new_id, gear2, old_id),
    )


def insert_guess(conn: sqlite3.Connection, term: str, reading: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO guessed_terms (term, reading, created_at) VALUES (?, ?, ?)",
        (term, reading, created_at),
    )


def load_guess(conn: sqlite3.Connection, term: str):
    return conn.execute(
        "SELECT term, reading FROM guessed_terms WHERE term = ?",
        (term,),
    ).fetchone()
