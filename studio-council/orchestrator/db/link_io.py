"""Link a ledger row to where it landed, and write traceability from those links."""

import sqlite3

from orchestrator.db.cell import cell


def link(conn, ledger_id: str, target: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO ledger_links (ledger_id, target) VALUES (?, ?)",
        (ledger_id, target),
    )


def unlinked(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT id, kind, statement FROM owner_ledger"
        " WHERE valid_to IS NULL AND kind IN ('decision', 'principle', 'correction', 'ask')"
        " AND NOT EXISTS (SELECT 1 FROM ledger_links WHERE ledger_links.ledger_id = owner_ledger.id)"
    ).fetchall()
    return [{"id": cell(row, "id", 0), "kind": cell(row, "kind", 1), "statement": cell(row, "statement", 2)} for row in rows]


def linked(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT ledger_id, target FROM ledger_links ORDER BY ledger_id"
    ).fetchall()
    return [{"ledger_id": cell(row, "ledger_id", 0), "target": cell(row, "target", 1)} for row in rows]


def write_trace(conn, row_id: str, ledger_id: str, target: str, found_at: str) -> None:
    conn.execute(
        "INSERT INTO traceability (id, ledger_id, target, found_at) VALUES (?, ?, ?, ?)",
        (row_id, ledger_id, target, found_at),
    )


def traces(conn) -> list[str]:
    rows = conn.execute("SELECT ledger_id FROM traceability ORDER BY found_at").fetchall()
    return [cell(row, "ledger_id", 0) for row in rows]
