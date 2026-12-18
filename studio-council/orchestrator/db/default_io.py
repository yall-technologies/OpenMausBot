"""Record one owner default for a question he did not answer."""

import sqlite3


def insert_default(conn: sqlite3.Connection, piece_id: str, question: str, choice: str, why: str, undoable: int, change_word: str, state: str) -> None:
    if not all((piece_id, question, choice, why, change_word)):
        raise ValueError("an owner default records the question, the choice, why, and the change word")
    conn.execute(
        "INSERT INTO owner_defaults (piece_id, question, choice, why, undoable, change_word, state)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (piece_id, question, choice, why, undoable, change_word, state),
    )
