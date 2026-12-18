"""Set the core flag. The quote and the statement stay locked."""

import sqlite3


def set_ledger_core(conn: sqlite3.Connection, row_id: str, core: int) -> None:
    if core not in {0, 1}:
        raise ValueError("core is 0 or 1")
    updated = conn.execute("UPDATE owner_ledger SET core = ? WHERE id = ?", (core, row_id))
    if updated.rowcount != 1:
        raise LookupError(row_id)
