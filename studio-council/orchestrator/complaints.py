"""Match a complaint to an open or fixed row by word cosine."""

import sqlite3
from collections import Counter

from orchestrator.db.ids import new_id
from orchestrator.db.insert_complaint import insert_complaint
from orchestrator.db.list_complaints import list_complaints
from orchestrator.db.update_complaint import update_complaint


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
    best = None
    score = 0.0
    for row_id, said, status, times_said in list_complaints(conn):
        current = cosine(words, said)
        if current > score:
            best = (row_id, status, times_said)
            score = current
    if best and score >= 0.85:
        row_id, status, times_said = best
        update_complaint(conn, row_id, times_said + 1, "recurred" if status == "fixed" else status, said_at)
        return row_id
    row_id = new_id()
    insert_complaint(conn, row_id, words, said_at)
    return row_id
