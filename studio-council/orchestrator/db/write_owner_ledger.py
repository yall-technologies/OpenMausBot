"""Insert one Owner-ledger row. The quote must already be in the source text."""

import sqlite3

from orchestrator.db.ids import new_id


def write_owner_ledger(conn: sqlite3.Connection, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str, source_message: str | None = None) -> str:
    if quote.lower() not in source.lower():
        raise ValueError("quote is not in the source message")
    row_id = new_id()
    conn.execute(
        "INSERT INTO owner_ledger (id, topic, statement, quote, source_message, kind, said_at, logged_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, topic, statement, quote, source_message or source, kind, said_at, said_at),
    )
    return row_id
