"""Reuse answers and the tables already in this database."""

import sqlite3


def table_names(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return [row[0] for row in rows]


def insert_reuse(conn: sqlite3.Connection, task_id: str, milestone: str, table_name: str, answer: str) -> None:
    conn.execute(
        "INSERT INTO reuse_answers (task_id, milestone, table_name, answer) VALUES (?, ?, ?, ?)",
        (task_id, milestone, table_name, answer),
    )


def reuse_rows(conn: sqlite3.Connection, milestone: str) -> list:
    return conn.execute(
        "SELECT task_id, table_name, answer FROM reuse_answers WHERE milestone = ?",
        (milestone,),
    ).fetchall()
