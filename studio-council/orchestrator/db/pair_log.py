"""Store one label for a pair of ledger rows. An unsure pair asks nobody."""

import sqlite3

from orchestrator.db.cell import cell
from orchestrator.db.ids import new_id

LABELS = {"same", "refines", "replaces", "unrelated", "replaced_unsure"}


def insert_pair(conn: sqlite3.Connection, old_id: str, newer_id: str | None, label: str, asked: int) -> str:
    if label not in LABELS:
        raise ValueError(label)
    if asked not in {0, 1}:
        raise ValueError("asked is 0 or 1")
    row_id = new_id()
    conn.execute(
        "INSERT INTO pair_log (id, old_id, new_id, label, asked) VALUES (?, ?, ?, ?, ?)",
        (row_id, old_id, newer_id, label, asked),
    )
    return row_id


def labels_for(conn: sqlite3.Connection, old_id: str) -> list[tuple]:
    rows = conn.execute("SELECT label, asked FROM pair_log WHERE old_id = ?", (old_id,)).fetchall()
    return [(cell(row, "label", 0), cell(row, "asked", 1)) for row in rows]


def add_source(conn: sqlite3.Connection, ledger_id: str, message_id: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO ledger_sources (ledger_id, message_id) VALUES (?, ?)",
        (ledger_id, message_id),
    )


def sources(conn: sqlite3.Connection, ledger_id: str) -> list[str]:
    rows = conn.execute(
        "SELECT message_id FROM ledger_sources WHERE ledger_id = ? ORDER BY message_id",
        (ledger_id,),
    ).fetchall()
    return [cell(row, "message_id", 0) for row in rows]
