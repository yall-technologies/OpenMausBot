"""Write the pack, the recall row, the grounding row, and the question."""

import sqlite3


def insert_recall(conn: sqlite3.Connection, row_id: str, query: str, returned_ids: str, judged_at: str) -> str:
    event_id = row_id + "-event"
    conn.execute(
        "INSERT INTO events (id, kind, created_at) VALUES (?, 'status', ?)",
        (event_id, judged_at),
    )
    conn.execute(
        "INSERT INTO recall_log (id, event_id, query, returned_ids, used_ids, judged_at) VALUES (?, ?, ?, ?, '[]', ?)",
        (row_id, event_id, query, returned_ids, judged_at),
    )
    return event_id


def insert_pack(conn: sqlite3.Connection, pack_id: str, message_id: str, bot: str, built_at: str, entry_ids: str, tokens: int) -> None:
    if tokens > 2400:
        raise ValueError("pack over 2400 tokens")
    conn.execute(
        "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens) VALUES (?, ?, ?, ?, ?, ?)",
        (pack_id, message_id, bot, built_at, entry_ids, tokens),
    )


def pack_time(conn: sqlite3.Connection, pack_id: str) -> str:
    row = conn.execute("SELECT built_at FROM context_packs WHERE id = ?", (pack_id,)).fetchone()
    if row is None:
        raise KeyError(pack_id)
    return row[0]


def insert_grounding(conn: sqlite3.Connection, row_id: str, pack_id: str, replied_at: str, result: str, failed_check: str | None, asked: int) -> None:
    conn.execute(
        "INSERT INTO grounding_log (id, pack_id, replied_at, result, failed_check, asked_question) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, pack_id, replied_at, result, failed_check, asked),
    )


def insert_question(conn: sqlite3.Connection, row_id: str, text: str, asked_at: str, answer: str) -> None:
    conn.execute(
        "INSERT INTO questions_asked (id, text, asked_at, answer) VALUES (?, ?, ?, ?)",
        (row_id, text, asked_at, answer),
    )


def questions(conn: sqlite3.Connection) -> list:
    return list(conn.execute("SELECT text FROM questions_asked"))


def insert_reaudit(conn: sqlite3.Connection, row_id: str, detail: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO reaudit_triggers (id, name, detail, created_at) VALUES (?, 'straight-answers', ?, ?)",
        (row_id, detail, created_at),
    )
