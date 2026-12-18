"""Read-only Mission Control rows."""

import sqlite3


def snapshot(conn: sqlite3.Connection) -> dict:
    paused = conn.execute("SELECT paused FROM system_controls WHERE id = 1").fetchone()
    ideas = conn.execute(
        "SELECT slug, title, state, deadline FROM workspaces ORDER BY created_at"
    ).fetchall()
    brakes = conn.execute(
        "SELECT milestone, workspace, attempt, plan, escalations, action, interrupted FROM brake_state ORDER BY milestone"
    ).fetchall()
    forecasts = conn.execute(
        "SELECT workspace, p50_finish, p80_finish, p90_finish, on_time_probability FROM forecasts ORDER BY made_at DESC"
    ).fetchall()
    return {
        "paused": bool(paused[0]) if paused else False,
        "ideas": [dict(row) for row in ideas],
        "brakes": [dict(row) for row in brakes],
        "forecasts": [dict(row) for row in forecasts],
    }
