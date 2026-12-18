"""Read one context pack row."""

import sqlite3

from orchestrator.db.cell import cell


def read_pack(conn: sqlite3.Connection, pack_id: str) -> str | None:
    if not pack_id:
        return None
    row = conn.execute("SELECT id FROM context_packs WHERE id = ?", (pack_id,)).fetchone()
    return cell(row, "id", 0)
