"""Insert the context pack row that must exist before a model call."""

import sqlite3


def insert_pack(conn: sqlite3.Connection, pack_id: str, message_id: str, bot: str, built_at: str, entry_ids: str, tokens: int) -> None:
    if tokens > 2400:
        raise ValueError("pack over 2400 tokens")
    if not all((pack_id, message_id, bot, built_at, entry_ids)):
        raise ValueError("a pack row needs an id, a message, a bot, a time, and entries")
    conn.execute(
        "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens) VALUES (?, ?, ?, ?, ?, ?)",
        (pack_id, message_id, bot, built_at, entry_ids, tokens),
    )
