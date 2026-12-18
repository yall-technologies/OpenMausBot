"""Store the spoken flag beside a ledger row and read the row with every field."""

import sqlite3

from orchestrator.db.cell import cell


def save_spoken(conn, ledger_id: str, source_message_id: str, spoken: int, extra_sources: str = "[]") -> None:
    conn.execute(
        "INSERT INTO ledger_spoken (ledger_id, source_message_id, spoken, extra_sources) VALUES (?, ?, ?, ?)",
        (ledger_id, source_message_id, spoken, extra_sources),
    )


def full_row(conn, ledger_id: str) -> dict:
    row = conn.execute(
        "SELECT owner_ledger.topic, owner_ledger.statement, owner_ledger.quote, ledger_spoken.source_message_id,"
        " ledger_spoken.spoken, owner_ledger.said_at, owner_ledger.logged_at, owner_ledger.valid_to,"
        " owner_ledger.superseded_by, owner_ledger.core"
        " FROM owner_ledger JOIN ledger_spoken ON ledger_spoken.ledger_id = owner_ledger.id"
        " WHERE owner_ledger.id = ?",
        (ledger_id,),
    ).fetchone()
    if row is None:
        raise LookupError(ledger_id)
    return {
        "topic": cell(row, "topic", 0),
        "statement": cell(row, "statement", 1),
        "quote": cell(row, "quote", 2),
        "source_message_id": cell(row, "source_message_id", 3),
        "spoken": cell(row, "spoken", 4),
        "said_at": cell(row, "said_at", 5),
        "logged_at": cell(row, "logged_at", 6),
        "valid_to": cell(row, "valid_to", 7),
        "superseded_by": cell(row, "superseded_by", 8),
        "core": cell(row, "core", 9),
    }
