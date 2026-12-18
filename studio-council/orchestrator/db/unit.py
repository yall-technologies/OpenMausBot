"""Transactions and row reads for tracker.db."""

import sqlite3
from pathlib import Path


class Unit:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.depth = 0

    def transaction(self):
        return _Transaction(self)


class _Transaction:
    def __init__(self, unit: Unit):
        self.unit = unit

    def __enter__(self):
        if self.unit.depth == 0:
            self.unit.conn.execute("BEGIN IMMEDIATE")
        self.unit.depth += 1
        return self.unit

    def __exit__(self, exc_type, exc, tb):
        self.unit.depth -= 1
        if self.unit.depth == 0:
            if exc_type is None:
                self.unit.conn.commit()
            else:
                self.unit.conn.rollback()
        return False


def open_db(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def open_readonly(path: Path) -> sqlite3.Connection:
    uri = f"file:{path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def ping_db(conn: sqlite3.Connection):
    return conn.execute("PRAGMA user_version").fetchone()


def checkpoint(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def copy_db(source: Path, dest: Path) -> None:
    src = open_db(source)
    dst = open_db(dest)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()


def rows(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, args)]
