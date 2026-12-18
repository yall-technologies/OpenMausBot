"""Write a ledger row only when the quote is in the source message. Never use qwen3-8b."""

import sqlite3

from orchestrator.db.ids import new_id


def extract(model: str) -> None:
    if model == "qwen3-8b":
        raise ValueError("qwen3-8b is never the extractor")


def add(conn: sqlite3.Connection, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str) -> str:
    if quote.lower() not in source.lower():
        raise ValueError("quote is not in the source message")
    row_id = new_id()
    conn.execute(
        "INSERT INTO owner_ledger (id, topic, statement, quote, source_message, kind, said_at, logged_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, topic, statement, quote, source, kind, said_at, said_at),
    )
    return row_id
