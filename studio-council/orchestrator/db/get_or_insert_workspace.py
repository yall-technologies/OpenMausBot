"""Return the existing workspace row, or insert one."""

import sqlite3


def get_or_insert_workspace(conn: sqlite3.Connection, slug: str, title: str, summary: str, path: str, branch: str, created_at: str) -> sqlite3.Row:
    conn.row_factory = sqlite3.Row
    found = conn.execute("SELECT * FROM workspaces WHERE slug = ?", (slug,)).fetchone()
    if found:
        return found
    conn.execute(
        "INSERT INTO workspaces (slug, title, summary, path, branch, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (slug, title, summary, path, branch, created_at),
    )
    return conn.execute("SELECT * FROM workspaces WHERE slug = ?", (slug,)).fetchone()
