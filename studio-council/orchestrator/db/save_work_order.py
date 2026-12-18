"""Store one accepted work order."""

import json
import sqlite3


def save_work_order(conn: sqlite3.Connection, row_id: str, order: dict, created_at: str) -> None:
    conn.execute(
        "INSERT INTO work_orders (id, body_json, created_at) VALUES (?, ?, ?)",
        (row_id, json.dumps(order), created_at),
    )
