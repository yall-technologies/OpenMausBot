"""Match a complaint to an open or fixed row by word cosine."""

import sqlite3
from collections import Counter

from orchestrator.db.ids import new_id


def cosine(left: str, right: str) -> float:
    a = Counter(left.lower().split())
    b = Counter(right.lower().split())
    keys = set(a) | set(b)
    dot = sum(a[key] * b[key] for key in keys)
    na = sum(value * value for value in a.values()) ** 0.5
    nb = sum(value * value for value in b.values()) ** 0.5
    if not na or not nb:
        return 0.0
    return dot / (na * nb)


def file_complaint(conn: sqlite3.Connection, words: str, said_at: str) -> str:
    rows = conn.execute("SELECT id, words, status, times_said FROM complaints").fetchall()
    best = None
    score = 0.0
    for row in rows:
        current = cosine(words, row[1])
        if current > score:
            best, score = row, current
    if best and score >= 0.85:
        status = "recurred" if best[2] == "fixed" else best[2]
        conn.execute(
            "UPDATE complaints SET times_said = ?, status = ?, last_said_at = ? WHERE id = ?",
            (best[3] + 1, status, said_at, best[0]),
        )
        return best[0]
    row_id = new_id()
    conn.execute(
        "INSERT INTO complaints (id, words, times_said, last_said_at, status) VALUES (?, ?, 1, ?, 'open')",
        (row_id, words, said_at),
    )
    return row_id
