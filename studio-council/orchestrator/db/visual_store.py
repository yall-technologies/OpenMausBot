"""Stored visual-audit manifests and the six accessibility proofs."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows

A11Y = (
    "keyboard",
    "focus",
    "reader",
    "zoom",
    "colour",
    "errors",
)


def attach_manifest(conn: sqlite3.Connection, commit_sha: str, pr_ref: str, manifest_hash: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO visual_manifests (id, commit_sha, pr_ref, manifest_hash, at) VALUES (?, ?, ?, ?, ?)",
        (row_id, commit_sha, pr_ref, manifest_hash, at),
    )
    return row_id


def manifest_for(conn: sqlite3.Connection, pr_ref: str) -> dict | None:
    found = rows(conn, "SELECT * FROM visual_manifests WHERE pr_ref = ?", (pr_ref,))
    return found[0] if found else None


def add_a11y(conn: sqlite3.Connection, item_id: str, check_name: str, shot_path: str) -> None:
    if check_name not in A11Y:
        raise ValueError(f"unknown accessibility check {check_name}")
    conn.execute(
        "INSERT INTO a11y_proof (item_id, check_name, shot_path) VALUES (?, ?, ?)",
        (item_id, check_name, shot_path),
    )


def a11y_for(conn: sqlite3.Connection, item_id: str) -> list[dict]:
    return rows(conn, "SELECT * FROM a11y_proof WHERE item_id = ? ORDER BY check_name", (item_id,))
