"""Read and write procedure versions."""

import json
import sqlite3


def latest_procedure(conn: sqlite3.Connection, kind: str) -> dict | None:
    row = conn.execute(
        "SELECT version, steps_json FROM procedures WHERE kind = ? ORDER BY version DESC LIMIT 1",
        (kind,),
    ).fetchone()
    if row is None:
        return None
    return {"kind": kind, "version": row[0], "steps": json.loads(row[1])}


def insert_procedure(conn: sqlite3.Connection, kind: str, version: int, steps: list[str], updated_at: str) -> None:
    conn.execute(
        "INSERT INTO procedures (kind, version, steps_json, updated_at) VALUES (?, ?, ?, ?)",
        (kind, version, json.dumps(steps), updated_at),
    )
