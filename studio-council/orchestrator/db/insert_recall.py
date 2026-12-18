"""Record the recall outcome after a milestone closes."""

import sqlite3

OUTCOMES = {"hit", "unused", "miss", "gap"}


def insert_recall(conn: sqlite3.Connection, row_id: str, event_id: str, outcome: str, judged_at: str) -> None:
    if outcome not in OUTCOMES:
        raise ValueError(outcome)
    if not all((row_id, event_id, judged_at)):
        raise ValueError("a recall row needs an event and a time")
    conn.execute(
        "INSERT INTO recall_log (id, event_id, query, returned_ids, used_ids, outcome, judged_at) VALUES (?, ?, '', '', '[]', ?, ?)",
        (row_id, event_id, outcome, judged_at),
    )
