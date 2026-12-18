"""Read and write one transcript turn."""

import sqlite3


def insert_turn(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO transcript_turns (id, thread_id, call_id, speaker, to_bot, text, text_corrected,"
        " spoken, audio_path, said_at, source_id, delivered) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row.get("thread_id"), row.get("call_id"), row["speaker"], row.get("to_bot"),
            row["text"], row.get("text_corrected"), row.get("spoken", 0), row.get("audio_path"),
            row["said_at"], row.get("source_id"), row.get("delivered", "yes"),
        ),
    )


def turns(conn: sqlite3.Connection) -> list:
    return list(conn.execute("SELECT * FROM transcript_turns ORDER BY said_at, id"))
