"""Insert one append-only ledger row."""

import sqlite3

KINDS = {"decision", "fact", "preference", "principle", "correction", "ask"}


def insert_ledger(conn: sqlite3.Connection, row_id: str, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str) -> None:
    if kind not in KINDS:
        raise ValueError(kind)
    if not all((row_id, topic, statement, quote, source, said_at)):
        raise ValueError("a ledger row needs every field")
    conn.execute(
        "INSERT INTO owner_ledger (id, topic, statement, quote, source_message, kind, said_at, logged_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, topic, statement, quote, source, kind, said_at, said_at),
    )
