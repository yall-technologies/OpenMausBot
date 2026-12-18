"""Log one outbound payload by hash, size, model, and result."""

import sqlite3


def insert_outbound(conn: sqlite3.Connection, row_id: str, payload_hash: str, size: int, model: str, result: str) -> None:
    if not all((row_id, payload_hash, model, result)) or size < 0:
        raise ValueError("an outbound log needs a hash, a size, a model, and a result")
    conn.execute(
        "INSERT INTO outbound_log (id, payload_hash, size, model, result) VALUES (?, ?, ?, ?, ?)",
        (row_id, payload_hash, size, model, result),
    )
