"""Correct one transcript and copy it to the cloud mirror."""

import sqlite3


def correct_turn(conn: sqlite3.Connection, turn_id: str, corrected: str) -> None:
    before = conn.execute("SELECT text FROM transcript_turns WHERE id = ?", (turn_id,)).fetchone()
    if before is None:
        raise KeyError(turn_id)
    conn.execute("UPDATE transcript_turns SET text_corrected = ? WHERE id = ?", (corrected, turn_id))


def mirror_turns(conn: sqlite3.Connection) -> int:
    rows = conn.execute("SELECT id, text, said_at FROM transcript_turns").fetchall()
    for row in rows:
        conn.execute(
            "INSERT OR IGNORE INTO transcript_cloud (id, text, said_at) VALUES (?, ?, ?)",
            (row[0], row[1], row[2]),
        )
    return len(rows)


def original_text(conn: sqlite3.Connection, turn_id: str) -> str:
    return conn.execute("SELECT text FROM transcript_turns WHERE id = ?", (turn_id,)).fetchone()[0]


def insert_shadow(conn: sqlite3.Connection, row_id: str, improvement_id: str, message_id: str, live: str, candidate: str, now: str) -> None:
    conn.execute(
        "INSERT INTO shadow_runs (id, improvement_id, message_id, live_result, shadow_result, ran_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, improvement_id, message_id, live, candidate, now),
    )


def insert_golden(conn: sqlite3.Connection, row_id: str, topic: str, asked_at: str) -> None:
    conn.execute(
        "INSERT INTO questions_asked (id, text, asked_at) VALUES (?, ?, ?)",
        (row_id, f"What is the current statement of {topic}?", asked_at),
    )
