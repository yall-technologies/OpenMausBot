"""Promises, misses, and forecast ratios."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_promise(conn: sqlite3.Connection, council: str, week: str, promised: int, done: int) -> None:
    conn.execute(
        "INSERT INTO promises (id, council, week, promised, done) VALUES (?, ?, ?, ?, ?)",
        (new_id(), council, week, promised, done),
    )


def kept(conn: sqlite3.Connection, council: str, week: str):
    return conn.execute(
        "SELECT council, week, promised, done FROM v_promise_kept WHERE council = ? AND week = ?",
        (council, week),
    ).fetchone()


def insert_miss(conn: sqlite3.Connection, council: str, week: str, reason: str, root_cause: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO promise_misses (id, council, week, reason, root_cause) VALUES (?, ?, ?, ?, ?)",
        (row_id, council, week, reason, root_cause),
    )
    return row_id


def insert_ratio(conn: sqlite3.Connection, kind: str, actual: float, first_forecast: float) -> None:
    conn.execute(
        "INSERT INTO plan_ratios (kind, actual, first_forecast) VALUES (?, ?, ?)",
        (kind, actual, first_forecast),
    )


def ratios(conn: sqlite3.Connection, kind: str) -> list:
    return conn.execute(
        "SELECT actual, first_forecast FROM plan_ratios WHERE kind = ?",
        (kind,),
    ).fetchall()
