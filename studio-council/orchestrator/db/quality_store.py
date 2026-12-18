"""Nightly quality counts and the two template signatures."""

import json
import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def save_counts(conn: sqlite3.Connection, night: str, counts: dict) -> None:
    conn.execute(
        "INSERT INTO quality_counts (id, night, counts_json) VALUES (?, ?, ?) ON CONFLICT(night) DO UPDATE SET counts_json = excluded.counts_json",
        (new_id(), night, json.dumps(counts)),
    )


def nights(conn: sqlite3.Connection) -> list[dict]:
    found = rows(conn, "SELECT night, counts_json FROM quality_counts ORDER BY night DESC LIMIT 2")
    return [{"night": row["night"], "counts": json.loads(row["counts_json"])} for row in found]


def sign_template(conn: sqlite3.Connection, seat: str, at: str) -> None:
    if seat not in {"architect", "security"}:
        raise ValueError("template seats are architect and security")
    conn.execute(
        "INSERT INTO template_signs (seat, signed_at) VALUES (?, ?) ON CONFLICT(seat) DO UPDATE SET signed_at = excluded.signed_at",
        (seat, at),
    )


def template_seats(conn: sqlite3.Connection) -> set[str]:
    return {row["seat"] for row in rows(conn, "SELECT seat FROM template_signs")}


def table_names(conn: sqlite3.Connection) -> set[str]:
    return {row["name"] for row in rows(conn, "SELECT name FROM sqlite_master WHERE type = 'table'")}
