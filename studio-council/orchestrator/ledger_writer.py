"""Write a ledger row only when the quote is in the source message. Never use qwen3-8b."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.insert_ledger import insert_ledger


def extract(model: str) -> None:
    if model == "qwen3-8b":
        raise ValueError("qwen3-8b is never the extractor")


def add(conn: sqlite3.Connection, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str) -> str:
    folded_quote = " ".join(quote.lower().split())
    folded_source = " ".join(source.lower().split())
    if not folded_quote or folded_quote not in folded_source:
        raise ValueError("quote is not in the source message")
    row_id = new_id()
    insert_ledger(conn, row_id, topic, statement, quote, source, kind, said_at)
    return row_id
