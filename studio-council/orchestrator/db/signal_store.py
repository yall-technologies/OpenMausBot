"""Screen signals, the level a screen must hold, and design-pattern memory."""

import sqlite3

from orchestrator.db.unit import rows

FOUR = ("journey_finished", "dead_clicks", "time_to_first_action", "errors_shown")


def write_signal(conn: sqlite3.Connection, app: str, screen: str, metric: str, period: str, value: float, source: str) -> None:
    conn.execute(
        "INSERT INTO ui_signals (app_slug, screen, metric, period, value, source) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(app_slug, screen, metric, period, source) DO UPDATE SET value = excluded.value",
        (app, screen, metric, period, value, source),
    )


def signals_for(conn: sqlite3.Connection, app: str, screen: str, source: str | None = None) -> list[dict]:
    if source is None:
        return rows(conn, "SELECT * FROM ui_signals WHERE app_slug = ? AND screen = ? ORDER BY metric, source", (app, screen))
    return rows(
        conn,
        "SELECT * FROM ui_signals WHERE app_slug = ? AND screen = ? AND source = ? ORDER BY metric",
        (app, screen, source),
    )


def signal_columns(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "PRAGMA table_info(ui_signals)")


def set_level(conn: sqlite3.Connection, app: str, screen: str, level: float) -> None:
    conn.execute(
        "INSERT INTO screen_levels (app_slug, screen, level) VALUES (?, ?, ?) "
        "ON CONFLICT(app_slug, screen) DO UPDATE SET level = excluded.level",
        (app, screen, level),
    )


def level_for(conn: sqlite3.Connection, app: str, screen: str) -> float | None:
    found = rows(conn, "SELECT level FROM screen_levels WHERE app_slug = ? AND screen = ?", (app, screen))
    if not found:
        return None
    return float(found[0]["level"])


def save_trial(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO design_trials (id, app_slug, screen, screen_type, change_name, before_score, after_score, shot_ref, state) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row["app_slug"], row["screen"], row["screen_type"], row["change_name"],
            row["before_score"], row["after_score"], row["shot_ref"], row["state"],
        ),
    )


def trial(conn: sqlite3.Connection, row_id: str) -> dict:
    return rows(conn, "SELECT * FROM design_trials WHERE id = ?", (row_id,))[0]


def remember_pattern(conn: sqlite3.Connection, row_id: str, app: str, screen_type: str, title: str, shot: str, at: str) -> None:
    conn.execute(
        "INSERT INTO organizational_memory (id, kind, title, body, workspace, role, task_kind, source_ref, created_at) "
        "VALUES (?, 'design_pattern', ?, ?, ?, 'design', ?, ?, ?)",
        (row_id, title, shot, app, screen_type, shot, at),
    )


def recall_patterns(conn: sqlite3.Connection, screen_type: str) -> list[dict]:
    return rows(
        conn,
        "SELECT id, title, source_ref, task_kind, workspace FROM organizational_memory "
        "WHERE kind = 'design_pattern' AND task_kind = ? ORDER BY created_at",
        (screen_type,),
    )
