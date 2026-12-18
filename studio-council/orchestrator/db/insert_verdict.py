"""Insert one counted Owner verdict."""

import sqlite3


def insert_verdict(conn: sqlite3.Connection, row_id: str, message_id: str, target_id: str, verdict: str, words: str, created_at: str) -> None:
    if verdict not in {"right", "partly", "wrong", "unclear"}:
        raise ValueError(verdict)
    if not all((row_id, message_id, target_id, words, created_at)):
        raise ValueError("a verdict needs a message, a target, the words, and a time")
    conn.execute(
        "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at, counted) VALUES (?, ?, 'item', ?, ?, 'one_word', ?, ?, 1)",
        (row_id, message_id, target_id, verdict, words, created_at),
    )
