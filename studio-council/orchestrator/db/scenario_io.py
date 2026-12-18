"""Scenario rows and branch switches."""

import sqlite3

from orchestrator.db.ids import new_id


def ensure_plan_columns(conn: sqlite3.Connection) -> None:
    nodes = {row[1] for row in conn.execute("PRAGMA table_info(plan_nodes)")}
    if "branch_of" not in nodes:
        conn.execute("ALTER TABLE plan_nodes ADD COLUMN branch_of TEXT")
    edges = {row[1] for row in conn.execute("PRAGMA table_info(plan_edges)")}
    if "alt_group" not in edges:
        conn.execute("ALTER TABLE plan_edges ADD COLUMN alt_group TEXT")


def insert_scenario(conn: sqlite3.Connection, node_id: str, event: str, signal_id: str, likelihood: float, cost_min: float, branch_root: str, source: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO plan_scenarios (id, node_id, event, signal_id, likelihood, cost_min, branch_root, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, node_id, event, signal_id, likelihood, cost_min, branch_root, source),
    )
    return row_id


def mark_rehearsed(conn: sqlite3.Connection, scenario_id: str, at: str) -> None:
    conn.execute("UPDATE plan_scenarios SET rehearsed_at = ? WHERE id = ?", (at, scenario_id))


def set_state(conn: sqlite3.Connection, node_id: str, state: str) -> None:
    conn.execute("UPDATE plan_nodes SET state = ? WHERE id = ?", (state, node_id))


def fire_signal(conn: sqlite3.Connection, signal_id: str, woken: str, parked: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO branch_switches (id, signal_id, woken, parked, created_at) VALUES (?, ?, ?, ?, ?)",
        (row_id, signal_id, woken, parked, at),
    )
    conn.execute("UPDATE plan_scenarios SET fired_at = ? WHERE signal_id = ?", (at, signal_id))
    return row_id


def switch_row(conn: sqlite3.Connection, signal_id: str):
    return conn.execute(
        "SELECT woken, parked FROM branch_switches WHERE signal_id = ?",
        (signal_id,),
    ).fetchone()
