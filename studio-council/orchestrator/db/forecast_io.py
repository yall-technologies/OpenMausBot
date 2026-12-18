"""Store one forecast row."""

import json
import sqlite3

from orchestrator.db.ids import new_id


def insert_forecast(conn: sqlite3.Connection, workspace: str, summary: dict, path: list[str], deadline: float, probability: float, choices: list[dict], made_at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO forecasts (id, workspace, made_at, p50_finish, p80_finish, p90_finish, critical_path, deadline, on_time_probability, options_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row_id, workspace, made_at, summary["p50"], summary["p80"], summary["p90"],
            json.dumps(path), deadline, probability, json.dumps(choices),
        ),
    )
    return row_id


def latest_forecast(conn: sqlite3.Connection, workspace: str):
    return conn.execute(
        "SELECT p50_finish, p80_finish, p90_finish, critical_path, on_time_probability FROM forecasts WHERE workspace = ? ORDER BY made_at DESC LIMIT 1",
        (workspace,),
    ).fetchone()
