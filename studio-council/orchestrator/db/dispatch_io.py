"""Dispatch rows and flip records."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_dispatch(conn: sqlite3.Connection, item_id: str, bot: str, seq: int) -> None:
    conn.execute(
        "INSERT INTO dispatches (id, item_id, bot, seq) VALUES (?, ?, ?, ?)",
        (new_id(), item_id, bot, seq),
    )


def bots_for(conn: sqlite3.Connection, item_id: str) -> list[str]:
    rows = conn.execute(
        "SELECT bot FROM dispatches WHERE item_id = ? ORDER BY seq",
        (item_id,),
    ).fetchall()
    return [row[0] for row in rows]


def insert_cause(conn: sqlite3.Connection, question: str, framed: str, opposite: str, created_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO root_causes (id, question, framed, opposite, created_at) VALUES (?, ?, ?, ?, ?)",
        (row_id, question, framed, opposite, created_at),
    )
    return row_id


def insert_failed_idea(conn: sqlite3.Connection, idea: str, reason: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO failed_ideas (id, idea, reason, created_at) VALUES (?, ?, ?, ?)",
        (new_id(), idea, reason, created_at),
    )


def failed_idea(conn: sqlite3.Connection, idea: str):
    return conn.execute("SELECT idea, reason FROM failed_ideas WHERE idea = ?", (idea,)).fetchone()
