"""One replan per mission, and pass rate by seat and kind."""

import sqlite3

from orchestrator.db.ids import new_id


def note_finish(conn: sqlite3.Connection, mission: str, task_id: str) -> dict:
    conn.execute(
        "INSERT INTO mission_finishes (mission, task_id) VALUES (?, ?) ON CONFLICT(mission, task_id) DO NOTHING",
        (mission, task_id),
    )
    count = conn.execute(
        "SELECT COUNT(*) FROM mission_finishes WHERE mission = ?",
        (mission,),
    ).fetchone()[0]
    if count >= 2:
        conn.execute(
            "INSERT INTO mission_replans (mission, replans) VALUES (?, 1) ON CONFLICT(mission) DO NOTHING",
            (mission,),
        )
    replans = conn.execute(
        "SELECT replans FROM mission_replans WHERE mission = ?",
        (mission,),
    ).fetchone()
    return {"finishes": count, "replans": 0 if replans is None else replans[0]}


def insert_sample(conn: sqlite3.Connection, seat: str, kind: str, passed: int) -> None:
    conn.execute(
        "INSERT INTO pass_samples (id, seat, kind, passed) VALUES (?, ?, ?, ?)",
        (new_id(), seat, kind, passed),
    )


def pass_rate(conn: sqlite3.Connection, seat: str, kind: str):
    return conn.execute(
        "SELECT seat, kind, rate FROM v_pass_rate WHERE seat = ? AND kind = ?",
        (seat, kind),
    ).fetchone()
