"""Load and save one milestone's brake row."""

import json
import sqlite3

from orchestrator.brakes import fresh

_LISTS = ("signatures", "root_causes", "diffs")
_BOOLS = ("escalated", "interrupted", "has_plan_b", "parked", "owner_told")


def load_brake(conn: sqlite3.Connection, milestone: str) -> dict | None:
    row = conn.execute("SELECT * FROM brake_state WHERE milestone = ?", (milestone,)).fetchone()
    if row is None:
        return None
    state = fresh(bool(row["has_plan_b"]))
    for key in state:
        if key in _LISTS or key not in row.keys():
            continue
        state[key] = row[key]
    for key in _BOOLS:
        state[key] = bool(row[key])
    for key in _LISTS:
        state[key] = json.loads(row[f"{key}_json"])
    return state


def save_brake(conn: sqlite3.Connection, milestone: str, workspace: str, state: dict) -> None:
    conn.execute(
        """
        INSERT INTO brake_state (
          milestone, workspace, attempt, plan, escalated, escalations, interrupted, action,
          signatures_json, root_causes_json, diffs_json, model_rung, heals_left, has_plan_b,
          question_to, parked, owner_told
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(milestone) DO UPDATE SET
          workspace = excluded.workspace,
          attempt = excluded.attempt,
          plan = excluded.plan,
          escalated = excluded.escalated,
          escalations = excluded.escalations,
          interrupted = excluded.interrupted,
          action = excluded.action,
          signatures_json = excluded.signatures_json,
          root_causes_json = excluded.root_causes_json,
          diffs_json = excluded.diffs_json,
          model_rung = excluded.model_rung,
          heals_left = excluded.heals_left,
          has_plan_b = excluded.has_plan_b,
          question_to = excluded.question_to,
          parked = excluded.parked,
          owner_told = excluded.owner_told
        """,
        (
            milestone, workspace, state["attempt"], state["plan"], int(state["escalated"]),
            state["escalations"], int(state["interrupted"]), state["action"],
            json.dumps(state["signatures"]), json.dumps(state["root_causes"]), json.dumps(state["diffs"]),
            state["model_rung"], state["heals_left"], int(state["has_plan_b"]),
            state["question_to"], int(state["parked"]), int(state["owner_told"]),
        ),
    )
