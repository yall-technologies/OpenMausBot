"""Read and write the rules registry and the lines the compiler strips."""

import sqlite3

from orchestrator.db.cell import cell


def insert_rule(conn, row_id: str, file: str, locator: str, kind: str, text: str, ledger_id: str | None) -> None:
    if kind not in {"stop", "cap", "owner_ask"}:
        raise ValueError(kind)
    conn.execute(
        "INSERT OR IGNORE INTO rules_registry (id, file, locator, kind, text, source_ledger_id) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, file, locator, kind, text, ledger_id),
    )


def rule_texts(conn) -> list[str]:
    rows = conn.execute("SELECT text FROM rules_registry ORDER BY text").fetchall()
    return [cell(row, "text", 0) for row in rows]


def rule_for_text(conn, text: str):
    return conn.execute(
        "SELECT id, source_ledger_id FROM rules_registry WHERE text = ?",
        (text,),
    ).fetchone()


def loaded_ids(conn) -> list[str]:
    rows = conn.execute(
        "SELECT rules_registry.id FROM rules_registry"
        " JOIN owner_ledger ON owner_ledger.id = rules_registry.source_ledger_id"
        " WHERE owner_ledger.valid_to IS NULL"
    ).fetchall()
    return [cell(row, "id", 0) for row in rows]


def unsourced(conn) -> list[str]:
    rows = conn.execute(
        "SELECT rules_registry.text FROM rules_registry"
        " LEFT JOIN owner_ledger ON owner_ledger.id = rules_registry.source_ledger_id"
        " WHERE rules_registry.source_ledger_id IS NULL OR owner_ledger.valid_to IS NOT NULL"
    ).fetchall()
    return [cell(row, "text", 0) for row in rows]


def insert_stripped(conn, row_id: str, line: str, logged_at: str) -> None:
    conn.execute(
        "INSERT INTO stripped_lines (id, line, logged_at) VALUES (?, ?, ?)",
        (row_id, line, logged_at),
    )


def stripped(conn) -> list[str]:
    rows = conn.execute("SELECT line FROM stripped_lines ORDER BY logged_at").fetchall()
    return [cell(row, "line", 0) for row in rows]
