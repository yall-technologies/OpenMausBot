"""Apply numbered SQL files. The only place migrations are read."""

import sqlite3
from pathlib import Path


def apply_sql(conn: sqlite3.Connection, path: Path) -> None:
    conn.executescript(path.read_text())


def apply_dir(conn: sqlite3.Connection, folder: Path, names: list[str]) -> None:
    for name in names:
        apply_sql(conn, folder / name)
