"""Apply studio SQL files in name order."""

import sqlite3
from pathlib import Path


def apply_migrations(conn: sqlite3.Connection, folder: Path) -> list[str]:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
    applied = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
    names = []
    for path in sorted(folder.glob("*.sql")):
        if path.name.endswith(".down.sql") or path.name in applied:
            continue
        conn.executescript(path.read_text())
        conn.execute("INSERT INTO schema_migrations (name) VALUES (?)", (path.name,))
        names.append(path.name)
    return names
