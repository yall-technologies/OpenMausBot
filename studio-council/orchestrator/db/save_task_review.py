"""Store whether a bake-off task should be swapped and how many Owner turns followed the start."""

import sqlite3


def save_task_review(conn: sqlite3.Connection, task_id: str, swap: bool, owner_touches: int) -> None:
    if not task_id or owner_touches < 0:
        raise ValueError("a task review needs an id and a count")
    conn.execute(
        "INSERT INTO task_reviews (task_id, swap, owner_touches) VALUES (?, ?, ?) ON CONFLICT (task_id) DO UPDATE SET swap = excluded.swap, owner_touches = excluded.owner_touches",
        (task_id, 1 if swap else 0, owner_touches),
    )
