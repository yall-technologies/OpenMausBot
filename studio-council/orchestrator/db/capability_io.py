"""Capability rows, keys, and broken items."""

import sqlite3

from orchestrator.db.ids import new_id


def capability(conn: sqlite3.Connection, name: str):
    return conn.execute(
        "SELECT name, status, how, needs_json, setup_steps, test_cmd, last_result FROM capabilities WHERE name = ?",
        (name,),
    ).fetchone()


def save_capability(conn: sqlite3.Connection, name: str, status: str, how: str, needs_json: str, steps: str, test_cmd: str, result: str) -> None:
    conn.execute(
        "INSERT INTO capabilities (name, status, how, needs_json, setup_steps, test_cmd, last_result) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(name) DO UPDATE SET status = excluded.status, how = excluded.how, needs_json = excluded.needs_json, setup_steps = excluded.setup_steps, test_cmd = excluded.test_cmd, last_result = excluded.last_result",
        (name, status, how, needs_json, steps, test_cmd, result),
    )


def cards(conn: sqlite3.Connection) -> list:
    return conn.execute(
        "SELECT capability, position, title FROM setup_cards ORDER BY position"
    ).fetchall()


def insert_key(conn: sqlite3.Connection, capability_name: str, label: str, expires_on: str, stored_as: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO key_registry (id, capability, label, expires_on, secret_stored_as) VALUES (?, ?, ?, ?, ?)",
        (row_id, capability_name, label, expires_on, stored_as),
    )
    return row_id


def keys(conn: sqlite3.Connection) -> list:
    return conn.execute(
        "SELECT id, capability, label, expires_on, secret_stored_as FROM key_registry"
    ).fetchall()


def ready_names(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT name FROM capabilities WHERE status = 'ready'").fetchall()
    return [row[0] for row in rows]


def open_broken(conn: sqlite3.Connection, capability_name: str, created_at: str) -> str:
    existing = conn.execute(
        "SELECT id FROM broken_items WHERE capability = ?",
        (capability_name,),
    ).fetchone()
    if existing:
        return existing[0]
    row_id = new_id()
    conn.execute(
        "INSERT INTO broken_items (id, capability, severity, created_at) VALUES (?, ?, 'Broken', ?)",
        (row_id, capability_name, created_at),
    )
    return row_id
