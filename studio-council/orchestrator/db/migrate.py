"""One job: apply and undo the studio SQL migrations on a connection."""

import sqlite3
from pathlib import Path


FORBIDDEN = "20261217170000_idea_to_operation.sql"


def migration_files(folder: Path) -> list[Path]:
    return sorted(
        path for path in folder.glob("[0-9]*.sql")
        if not path.name.endswith(".down.sql") and path.name != FORBIDDEN
    )


def apply_all(conn: sqlite3.Connection, folder: Path) -> None:
    for path in migration_files(folder):
        conn.executescript(path.read_text())


def apply_file(conn: sqlite3.Connection, path: Path) -> None:
    conn.executescript(path.read_text())


def undo_file(conn: sqlite3.Connection, path: Path) -> None:
    down = path.with_name(path.name[:-4] + ".down.sql")
    conn.executescript(down.read_text())


def schema_dump(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return "\n".join(row[0] for row in rows)
