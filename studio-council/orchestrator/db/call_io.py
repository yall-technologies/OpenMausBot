"""Write a model-call row and a shadow candidate."""

import sqlite3

from orchestrator.db.ids import new_id


def insert_call(conn: sqlite3.Connection, row: dict) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO call_rows (id, prompt_id, prompt_hash, template_hash, model, seat, point_of_view, started_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, row["prompt_id"], row["prompt_hash"], row["template_hash"], row["model"], row["seat"], row["point_of_view"], row["started_at"]),
    )
    return row_id


def insert_shadow(conn: sqlite3.Connection, template_hash: str, schema_valid_rate: float, true_objection_rate: float, would_merge: float, reached_trial: bool) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO shadow_candidates (id, template_hash, schema_valid_rate, true_objection_rate, would_merge, reached_trial) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, template_hash, schema_valid_rate, true_objection_rate, would_merge, int(reached_trial)),
    )
    return row_id
