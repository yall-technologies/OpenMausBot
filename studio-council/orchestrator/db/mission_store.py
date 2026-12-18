"""Reads and writes for the Mission Control panels."""

import sqlite3
from datetime import datetime

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows

OWNER_KINDS = {"intake", "deploy", "cannot_build", "shipped", "morning"}


def ideas(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT slug, state, forecast_date, mission_fit FROM workspaces ORDER BY slug")


def set_fit(conn: sqlite3.Connection, slug: str, mission_fit: str) -> None:
    conn.execute("UPDATE workspaces SET mission_fit = ? WHERE slug = ?", (mission_fit, slug))


def add_span(conn: sqlite3.Connection, event_id: str, workspace: str, milestone: str, model: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO model_spans (id, event_id, workspace, milestone, model, at) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, event_id, workspace, milestone, model, at),
    )
    return row_id


def record_chaos(conn: sqlite3.Connection, release_id: str, fault: str, ok: int, message: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO chaos_results (id, release_id, fault, ok, message) VALUES (?, ?, ?, ?, ?)",
        (row_id, release_id, fault, ok, message),
    )
    return row_id


def chaos_for(conn: sqlite3.Connection, release_id: str) -> list[dict]:
    return rows(conn, "SELECT fault, ok, message FROM chaos_results WHERE release_id = ? ORDER BY fault", (release_id,))


def answer_widget(conn: sqlite3.Connection, item_id: str, answer: str) -> None:
    conn.execute(
        "INSERT INTO widget_answers (item_id, answer) VALUES (?, ?) ON CONFLICT(item_id) DO UPDATE SET answer = excluded.answer",
        (item_id, answer),
    )


def answers(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT item_id, answer FROM widget_answers ORDER BY item_id")


def widget_answer(conn: sqlite3.Connection, item_id: str) -> str | None:
    found = rows(conn, "SELECT answer FROM widget_answers WHERE item_id = ?", (item_id,))
    return found[0]["answer"] if found else None


def owner_note(conn: sqlite3.Connection, kind: str, body: str, at: str) -> str:
    if kind not in OWNER_KINDS:
        raise ValueError("that message is not sent to the Owner")
    row_id = new_id()
    conn.execute(
        "INSERT INTO owner_notes (id, kind, body, at) VALUES (?, ?, ?, ?)",
        (row_id, kind, body, at),
    )
    return row_id


def add_audit(conn: sqlite3.Connection, scope: str, at: str) -> str:
    row_id = new_id()
    conn.execute("INSERT INTO mission_audits (id, scope, at) VALUES (?, ?, ?)", (row_id, scope, at))
    return row_id


def set_brakes(conn, attempt: int, plan: str, escalations: int, minutes_left: int) -> None:
    conn.execute("DELETE FROM brake_state")
    conn.execute(
        "INSERT INTO brake_state (id, attempt, plan, escalations, minutes_left) VALUES (?, ?, ?, ?, ?)",
        (new_id(), attempt, plan, escalations, minutes_left),
    )


def brakes(conn) -> dict | None:
    found = rows(conn, "SELECT attempt, plan, escalations, minutes_left FROM brake_state")
    return found[0] if found else None


def add_position(conn, decision_id: str, model: str, position: str, signed: int) -> None:
    conn.execute(
        "INSERT INTO council_positions (id, decision_id, model, position, signed) VALUES (?, ?, ?, ?, ?)",
        (new_id(), decision_id, model, position, signed),
    )


def positions(conn) -> list[dict]:
    return rows(conn, "SELECT model, position, signed FROM council_positions ORDER BY model")


def set_machine(conn, model: str, up: int, memory_mb: int, queue: int) -> None:
    conn.execute(
        "INSERT INTO machine_status (model, up, memory_mb, queue) VALUES (?, ?, ?, ?) ON CONFLICT(model) DO UPDATE SET up = excluded.up, memory_mb = excluded.memory_mb, queue = excluded.queue",
        (model, up, memory_mb, queue),
    )


def machines(conn) -> list[dict]:
    return rows(conn, "SELECT model, up, memory_mb, queue FROM machine_status ORDER BY model")


def add_route(conn, item_id: str, pick: str) -> None:
    conn.execute("INSERT INTO route_picks (id, item_id, pick) VALUES (?, ?, ?)", (new_id(), item_id, pick))


def routes(conn) -> list[dict]:
    return rows(conn, "SELECT item_id, pick FROM route_picks ORDER BY item_id")


def set_step(conn, item_id: str, step: int, state: str) -> None:
    conn.execute(
        "INSERT INTO item_steps (item_id, step, state) VALUES (?, ?, ?) ON CONFLICT(item_id, step) DO UPDATE SET state = excluded.state",
        (item_id, step, state),
    )


def steps(conn, item_id: str) -> list[dict]:
    return rows(conn, "SELECT step, state FROM item_steps WHERE item_id = ? ORDER BY step", (item_id,))


def add_shot(conn, size: str, finding: str) -> None:
    conn.execute("INSERT INTO proof_shots (id, size, finding) VALUES (?, ?, ?)", (new_id(), size, finding))


def shots(conn) -> list[dict]:
    return rows(conn, "SELECT size, finding FROM proof_shots ORDER BY size")


def set_report(conn, day: str, lines: str) -> None:
    conn.execute(
        "INSERT INTO daily_reports (day, lines) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET lines = excluded.lines",
        (day, lines),
    )


def report_lines(conn) -> list[str]:
    found = rows(conn, "SELECT lines FROM daily_reports ORDER BY day DESC LIMIT 1")
    if not found:
        return []
    return [line for line in found[0]["lines"].splitlines() if line.strip()]


def add_trial(conn, name: str, at: str) -> None:
    conn.execute("INSERT INTO trials (id, name, at) VALUES (?, ?, ?)", (new_id(), name, at))


def trials(conn) -> list[str]:
    return [row["name"] for row in rows(conn, "SELECT name FROM trials ORDER BY name")]


def allow_push(conn, item_id: str, at: str) -> bool:
    found = rows(conn, "SELECT at FROM mission_push WHERE item_id = ?", (item_id,))
    if found:
        gap = (datetime.fromisoformat(at) - datetime.fromisoformat(found[0]["at"])).total_seconds()
        if gap < 1:
            return False
    conn.execute(
        "INSERT INTO mission_push (item_id, at) VALUES (?, ?) ON CONFLICT(item_id) DO UPDATE SET at = excluded.at",
        (item_id, at),
    )
    return True


def ask_status(conn, panel: str, at: str) -> int:
    conn.execute("INSERT INTO status_asks (id, panel, at) VALUES (?, ?, ?)", (new_id(), panel, at))
    found = rows(conn, "SELECT COUNT(*) AS n FROM status_asks WHERE panel = ?", (panel,))
    return int(found[0]["n"])


def add_catalog(conn, name: str, owner: str, test_name: str, last_verified: str, undo: str) -> None:
    conn.execute(
        "INSERT INTO studio_catalog (id, name, added_by_studio, owner_seat, test_name, last_verified, undo) VALUES (?, ?, 1, ?, ?, ?, ?)",
        (new_id(), name, owner, test_name, last_verified, undo),
    )


def catalog_rows(conn) -> list[dict]:
    return rows(conn, "SELECT name, added_by_studio, owner_seat, test_name, last_verified, undo FROM studio_catalog ORDER BY name")


def assert_readonly(conn: sqlite3.Connection) -> None:
    try:
        conn.execute("INSERT INTO mission_audits (id, scope, at) VALUES ('x', 'no', 'no')")
    except sqlite3.OperationalError as exc:
        if "readonly" in str(exc).lower():
            return
        raise
    raise RuntimeError("read-only connection accepted a write")


def turn_on_harness(conn, agent: str, at: str) -> dict:
    row_id = new_id()
    conn.execute(
        "INSERT INTO harness_plugins (id, agent, planted, seen_red, passed, active) VALUES (?, ?, 'planted case', 1, 0, 0)",
        (row_id, agent),
    )
    conn.execute("UPDATE harness_plugins SET passed = 1, active = 1 WHERE id = ?", (row_id,))
    add_trial(conn, agent, at)
    return {
        "id": row_id,
        "seen_red": 1,
        "passed": 1,
        "report": f"On. {agent} now checks the planted case. Proof: the case. To undo, tap Off.",
    }


def turn_off_harness(conn, row_id: str) -> dict:
    conn.execute("UPDATE harness_plugins SET active = 0, passed = 0 WHERE id = ?", (row_id,))
    found = rows(conn, "SELECT * FROM harness_plugins WHERE id = ?", (row_id,))
    return found[0]


def stale_catalog(conn, now: str, days: int = 30) -> list[str]:
    found = []
    limit = datetime.fromisoformat(now)
    for row in catalog_rows(conn):
        if not row["last_verified"]:
            found.append(row["name"])
            continue
        age = (limit - datetime.fromisoformat(row["last_verified"])).days
        if age >= days:
            found.append(row["name"])
    return found
