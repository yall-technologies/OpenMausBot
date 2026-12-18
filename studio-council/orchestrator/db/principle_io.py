"""KPI values, autonomy, and error budgets."""

import sqlite3


def insert_value(conn: sqlite3.Connection, node_id: str, as_of: str, value: str, colour: str, source_ref: str, capability_id: str | None) -> None:
    conn.execute(
        "INSERT INTO kpi_values (node_id, as_of, value, colour, source_ref, capability_id) VALUES (?, ?, ?, ?, ?, ?)",
        (node_id, as_of, value, colour, source_ref, capability_id),
    )


def insert_autonomy(conn: sqlite3.Connection, kind: str, subject_id: str, work_kind: str, level: int, changed_at: str) -> None:
    conn.execute(
        "INSERT INTO autonomy (subject_kind, subject_id, work_kind, level, clean_streak, uses, failures, changed_at) VALUES (?, ?, ?, ?, 0, 0, 0, ?)",
        (kind, subject_id, work_kind, level, changed_at),
    )


def insert_budget(conn: sqlite3.Connection, app: str, window_start: str, promise: str, probes: int, bad: int, used: float, spent: int) -> None:
    conn.execute(
        "INSERT INTO error_budgets (app, window_start, promise, probes, bad, used, spent) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (app, window_start, promise, probes, bad, used, spent),
    )
