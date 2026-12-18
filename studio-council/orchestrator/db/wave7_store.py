"""Model-call counts, alerts, outside-user rows, and screen scores."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows

ARM = ("report", "takedown", "help")


def call_count(conn: sqlite3.Connection, user_id: str) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM arm_model_calls WHERE user_id = ?", (user_id,))
    return int(found[0]["n"])


def add_call(conn: sqlite3.Connection, user_id: str, at: str) -> None:
    conn.execute("INSERT INTO arm_model_calls (id, user_id, at) VALUES (?, ?, ?)", (new_id(), user_id, at))


def save_eval(conn: sqlite3.Connection, name: str, passed: int, score: float, at: str) -> None:
    conn.execute(
        "INSERT INTO arm_eval_runs (id, name, passed, score, at) VALUES (?, ?, ?, ?, ?)",
        (new_id(), name, passed, score, at),
    )


def add_lesson(conn: sqlite3.Connection, lesson: str, at: str) -> str:
    row_id = new_id()
    conn.execute("INSERT INTO kit_updates (id, lesson, at) VALUES (?, ?, ?)", (row_id, lesson, at))
    return row_id


def add_alert(conn: sqlite3.Connection, kind: str, detail: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO preview_alerts (id, kind, detail, at) VALUES (?, ?, ?, ?)",
        (row_id, kind, detail, at),
    )
    return row_id


def alerts(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM preview_alerts ORDER BY at")


def open_account(conn: sqlite3.Connection, kind: str) -> str:
    row_id = new_id()
    flag = 0 if kind == "family" else 1
    conn.execute(
        "INSERT INTO outside_accounts (id, kind, outside_users, collector) VALUES (?, ?, ?, 'stopped')",
        (row_id, kind, flag),
    )
    if kind == "new":
        for name in ARM:
            conn.execute(
                "INSERT INTO arm_rows (id, account_id, name, state) VALUES (?, ?, ?, 'building')",
                (new_id(), row_id, name),
            )
    return row_id


def account(conn: sqlite3.Connection, row_id: str) -> dict:
    return rows(conn, "SELECT * FROM outside_accounts WHERE id = ?", (row_id,))[0]


def arm_state(conn: sqlite3.Connection, account_id: str) -> list[dict]:
    return rows(conn, "SELECT * FROM arm_rows WHERE account_id = ? ORDER BY name", (account_id,))


def set_collector(conn: sqlite3.Connection, account_id: str, collector: str) -> None:
    conn.execute("UPDATE outside_accounts SET collector = ? WHERE id = ?", (collector, account_id))


def set_arm(conn: sqlite3.Connection, account_id: str, state: str) -> None:
    conn.execute("UPDATE arm_rows SET state = ? WHERE account_id = ?", (state, account_id))


def fail_arm(conn: sqlite3.Connection, account_id: str, name: str) -> None:
    conn.execute(
        "UPDATE arm_rows SET state = 'building' WHERE account_id = ? AND name = ?",
        (account_id, name),
    )


def save_score(conn: sqlite3.Connection, screen: str, score: int, at: str) -> None:
    conn.execute(
        "INSERT INTO screen_scores (screen, score, at) VALUES (?, ?, ?) ON CONFLICT(screen) DO UPDATE SET score = excluded.score, at = excluded.at",
        (screen, score, at),
    )


def block_columns(conn: sqlite3.Connection) -> set[str]:
    found = rows(conn, "PRAGMA table_info(blocks)")
    return {row["name"] for row in found}
