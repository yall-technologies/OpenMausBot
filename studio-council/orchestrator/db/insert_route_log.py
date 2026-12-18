"""Write one route choice before the job starts."""

import sqlite3


def insert_labelled(conn: sqlite3.Connection, row_id: str, event_id: str, decided_at: str, label: str, overrides: str, candidates_json: str, picked: str, rule: str, level: int) -> None:
    conn.execute(
        "INSERT INTO route_log (id, event_id, decided_at, label_json, overrides_json, candidates_json, picked, rule, level)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, event_id, decided_at, label, overrides, candidates_json, picked, rule, level),
    )


def finish_route(conn: sqlite3.Connection, row_id: str, outcome: str, seconds: float, cost: float) -> None:
    if outcome not in {"pass_first", "pass_after_heal", "fail"}:
        raise ValueError(outcome)
    conn.execute(
        "UPDATE route_log SET outcome = ?, seconds = ?, cost = ? WHERE id = ?",
        (outcome, seconds, cost, row_id),
    )


def panel(conn: sqlite3.Connection) -> dict:
    picks = list(conn.execute("SELECT picked, COUNT(*) FROM route_log GROUP BY picked ORDER BY picked"))
    rates = list(conn.execute(
        "SELECT picked, SUM(CASE WHEN outcome = 'pass_first' THEN 1 ELSE 0 END), COUNT(*)"
        " FROM route_log GROUP BY picked ORDER BY picked"
    ))
    escalations = conn.execute(
        "SELECT COUNT(*) FROM route_log WHERE rule = 'andy' OR rule LIKE 'escalated%'"
    ).fetchone()[0]
    local = conn.execute(
        "SELECT COUNT(*) FROM route_log WHERE rule IN ('failover', 'offline', 'night')"
    ).fetchone()[0]
    return {"picks": picks, "pass_rate": rates, "escalations": escalations, "local": local}


def apply_live(conn: sqlite3.Connection) -> int:
    changed = 0
    found = conn.execute(
        "SELECT picked, COUNT(*), SUM(CASE WHEN outcome = 'pass_first' THEN 1 ELSE 0 END)"
        " FROM route_log GROUP BY picked"
    ).fetchall()
    for model, count, passed in found:
        if count < 10:
            continue
        changed += conn.execute(
            "UPDATE routes SET n = ?, passed_first_time = ? WHERE model = ? AND source = 'live'",
            (count, passed, model),
        ).rowcount
    return changed


def insert_route_log(conn: sqlite3.Connection, row_id: str, event_id: str, decided_at: str, candidates_json: str, picked: str, rule: str, level: int) -> None:
    if not all((row_id, event_id, decided_at, candidates_json, picked, rule)):
        raise ValueError("a route log needs the choice and the time")
    conn.execute(
        "INSERT INTO route_log (id, event_id, decided_at, candidates_json, picked, rule, level) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row_id, event_id, decided_at, candidates_json, picked, rule, level),
    )
