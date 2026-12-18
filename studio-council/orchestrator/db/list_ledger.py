"""Read ledger rows, close a replaced one, and keep current rows out of history."""

import sqlite3

from orchestrator.db.cell import cell


def _row(row) -> dict:
    return {
        "id": cell(row, "id", 0),
        "topic": cell(row, "topic", 1),
        "statement": cell(row, "statement", 2),
        "quote": cell(row, "quote", 3),
        "kind": cell(row, "kind", 4),
        "said_at": cell(row, "said_at", 5),
        "valid_to": cell(row, "valid_to", 6),
        "superseded_by": cell(row, "superseded_by", 7),
        "core": cell(row, "core", 8),
        "seq": cell(row, "seq", 9),
    }


def list_rows(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, topic, statement, quote, kind, said_at, valid_to, superseded_by, core, rowid AS seq"
        " FROM owner_ledger ORDER BY said_at, id"
    ).fetchall()
    return [_row(row) for row in rows]


def topic_exists(conn: sqlite3.Connection, topic: str) -> bool:
    return conn.execute("SELECT 1 FROM owner_ledger WHERE topic = ?", (topic,)).fetchone() is not None


def close_row(conn: sqlite3.Connection, old_id: str, new_id: str, said_at: str) -> None:
    updated = conn.execute(
        "UPDATE owner_ledger SET valid_to = ?, superseded_by = ? WHERE id = ? AND valid_to IS NULL",
        (said_at, new_id, old_id),
    )
    if updated.rowcount != 1:
        raise LookupError(old_id)


def history(conn: sqlite3.Connection, topic: str) -> list[dict]:
    return [row for row in list_rows(conn) if row["topic"] == topic and row["valid_to"]]


def current(conn: sqlite3.Connection) -> list[dict]:
    return [row for row in list_rows(conn) if not row["valid_to"]]


def mark_topic_core(conn: sqlite3.Connection, topic: str) -> int:
    updated = conn.execute(
        "UPDATE owner_ledger SET core = 1 WHERE topic = ? AND valid_to IS NULL",
        (topic,),
    )
    return updated.rowcount


def rows_after(conn: sqlite3.Connection, seq: int) -> list[dict]:
    return [row for row in list_rows(conn) if row["seq"] > seq]
