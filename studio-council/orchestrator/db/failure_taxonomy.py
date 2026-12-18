"""Store one failure-taxonomy cause."""

import sqlite3


def insert_taxonomy(conn: sqlite3.Connection, cause: str, meaning: str, now: str, example: str) -> None:
    if not cause or not meaning or not example:
        raise ValueError("a cause needs a meaning and an example")
    conn.execute(
        "INSERT OR IGNORE INTO failure_taxonomy (cause, meaning, added_at, first_example) VALUES (?, ?, ?, ?)",
        (cause, meaning, now, example),
    )
