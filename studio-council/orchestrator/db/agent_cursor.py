"""Remember the last ledger seq a bot was given."""

import sqlite3

from orchestrator.db.cell import cell


def save_cursor(conn: sqlite3.Connection, bot: str, last_seq: int, updated_at: str) -> None:
    conn.execute(
        "INSERT INTO agent_cursor (bot, last_seq, updated_at) VALUES (?, ?, ?)"
        " ON CONFLICT(bot) DO UPDATE SET last_seq = excluded.last_seq, updated_at = excluded.updated_at",
        (bot, last_seq, updated_at),
    )


def cursor_seq(conn: sqlite3.Connection, bot: str) -> int:
    row = conn.execute("SELECT last_seq FROM agent_cursor WHERE bot = ?", (bot,)).fetchone()
    if row is None:
        return 0
    return cell(row, "last_seq", 0)
