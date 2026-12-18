"""One function: insert one workspace row."""

import sqlite3


def insert_workspace(conn: sqlite3.Connection, slug: str, title: str, summary: str, path: str, branch: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO workspaces (slug, title, summary, path, branch, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (slug, title, summary, path, branch, created_at),
    )
