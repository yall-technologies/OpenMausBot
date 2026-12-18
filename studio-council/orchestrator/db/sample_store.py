"""The inspector's weekly sample of loop runs, and a root-cause row for a wrong judgement."""

import json
import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def recent_runs(conn: sqlite3.Connection, limit: int = 10) -> list[dict]:
    return rows(conn, "SELECT * FROM loop_runs ORDER BY rowid DESC LIMIT ?", (limit,))


def wrong_judgement(row: dict) -> bool:
    code = int(row["exit_code"])
    result = row["result"]
    if result == "fine":
        return code != 0
    if result == "tripped":
        return code != 10
    return code in {0, 10}


def file_wrong(conn: sqlite3.Connection, row: dict, at: str) -> None:
    evidence = json.dumps({
        "replay_ids": [],
        "changed": "judgement",
        "before": f"{row['result']} exit {row['exit_code']}",
        "after": "matches the exit-code contract",
    })
    try:
        conn.execute(
            "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at) VALUES (?, 'loop', ?, 'process', 'rule', ?, ?)",
            (new_id(), row["id"], evidence, at),
        )
    except sqlite3.IntegrityError:
        return
