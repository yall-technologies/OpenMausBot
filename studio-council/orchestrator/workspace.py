"""One workspace row per idea. A second create returns the first row."""

import sqlite3

from orchestrator.db.find_workspace import find_workspace
from orchestrator.db.insert_workspace import insert_workspace


def create(conn: sqlite3.Connection, slug: str, title: str, summary: str, path: str, branch: str, created_at: str) -> sqlite3.Row:
    conn.row_factory = sqlite3.Row
    found = find_workspace(conn, slug)
    if found is not None:
        return found
    insert_workspace(conn, slug, title, summary, path, branch, created_at)
    row = find_workspace(conn, slug)
    if row is None:
        raise LookupError(slug)
    return row
