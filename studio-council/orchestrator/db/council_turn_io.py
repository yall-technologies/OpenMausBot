"""Store one council turn and the rows its grounding reads."""

import sqlite3


def start_turn(conn: sqlite3.Connection, turn_id: str, council: str, thread_id: str | None, started_at: str) -> None:
    conn.execute(
        "INSERT INTO council_turns (id, council, thread_id, state, started_at) VALUES (?, ?, ?, 'running', ?)",
        (turn_id, council, thread_id, started_at),
    )


def set_pack(conn: sqlite3.Connection, turn_id: str, pack_id: str) -> None:
    conn.execute("UPDATE council_turns SET pack_id = ? WHERE id = ?", (pack_id, turn_id))


def set_stage(conn: sqlite3.Connection, turn_id: str, stage: int) -> None:
    conn.execute("UPDATE council_turns SET stage = ? WHERE id = ?", (stage, turn_id))


def add_call(conn: sqlite3.Connection, turn_id: str, prompt_tokens: int, completion_tokens: int) -> None:
    conn.execute(
        "UPDATE council_turns SET calls = calls + 1, prompt_tokens = prompt_tokens + ?,"
        " completion_tokens = completion_tokens + ? WHERE id = ?",
        (prompt_tokens, completion_tokens, turn_id),
    )


def finish_turn(conn: sqlite3.Connection, turn_id: str, state: str, finished_at: str, gate: str | None = None, error: str | None = None) -> None:
    conn.execute(
        "UPDATE council_turns SET state = ?, finished_at = ?, gate = ?, error = ? WHERE id = ?",
        (state, finished_at, gate, error, turn_id),
    )


def abandon_running(conn: sqlite3.Connection, finished_at: str) -> int:
    return conn.execute(
        "UPDATE council_turns SET state = 'failed', finished_at = ?, error = 'the proxy stopped during this turn'"
        " WHERE state = 'running'",
        (finished_at,),
    ).rowcount


def replace_stage(conn: sqlite3.Connection, turn_id: str, stage: int, seat: str, output: str, tries: int) -> None:
    conn.execute(
        "UPDATE turn_stages SET output = ?, tries = tries + ? WHERE turn_id = ? AND stage = ? AND seat = ?",
        (output, tries, turn_id, stage, seat),
    )


def memory_rows(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    rows = conn.execute(
        "SELECT m.id, COALESCE(m.body, m.title, '') FROM organizational_memory m"
        " LEFT JOIN memory_facts f ON f.memory_id = m.id"
        " WHERE COALESCE(f.archived, 0) = 0 AND f.replaced_by IS NULL AND COALESCE(m.trust, '') <> 'quarantined'"
        " ORDER BY m.created_at DESC LIMIT 500"
    ).fetchall()
    return [(row[0], row[1]) for row in rows if row[1]]


def open_inbox(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM inbox_items WHERE status IN ('pending', 'asked')").fetchone()[0]


def open_complaints(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM complaints WHERE status = 'open'").fetchone()[0]


def last_result(conn: sqlite3.Connection) -> str:
    row = conn.execute(
        "SELECT target_bot, finished_at FROM events WHERE state = 'done' AND result_path IS NOT NULL"
        " ORDER BY finished_at DESC LIMIT 1"
    ).fetchone()
    return f"{row[0]} answered at {row[1]}" if row else "none yet"
