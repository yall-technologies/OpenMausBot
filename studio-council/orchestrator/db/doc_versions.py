"""Store the hash last read for one spec file."""

import sqlite3

from orchestrator.db.cell import cell


def save_hash(conn: sqlite3.Connection, path: str, digest: str, seen_at: str) -> None:
    conn.execute(
        "INSERT INTO doc_versions (path, sha256, seen_at) VALUES (?, ?, ?)"
        " ON CONFLICT(path) DO UPDATE SET sha256 = excluded.sha256, seen_at = excluded.seen_at",
        (path, digest, seen_at),
    )


def current_hash(conn: sqlite3.Connection, path: str) -> str | None:
    row = conn.execute("SELECT sha256 FROM doc_versions WHERE path = ?", (path,)).fetchone()
    if row is None:
        return None
    return cell(row, "sha256", 0)
