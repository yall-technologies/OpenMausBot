"""Find one workspace by its exact slug."""

import sqlite3


def find_workspace(conn: sqlite3.Connection, slug: str):
    if not slug:
        raise ValueError("find needs a slug")
    return conn.execute("SELECT * FROM workspaces WHERE slug = ?", (slug,)).fetchone()
