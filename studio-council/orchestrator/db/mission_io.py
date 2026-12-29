"""Read what Mission Control shows and set the pause flag."""

import sqlite3


def _rows(cursor) -> list[dict]:
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def is_paused(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT value FROM system_controls WHERE key = 'paused'").fetchone()
    return row is not None and row[0] == "1"


def set_paused(conn: sqlite3.Connection, paused: bool) -> None:
    conn.execute(
        "INSERT INTO system_controls (key, value) VALUES ('paused', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        ("1" if paused else "0",),
    )


def event_counts(conn: sqlite3.Connection) -> dict[str, int]:
    return {row[0]: row[1] for row in conn.execute("SELECT state, COUNT(*) FROM events WHERE payload_path IS NOT NULL GROUP BY state")}


def recent_events(conn: sqlite3.Connection, limit: int = 30) -> list[dict]:
    return _rows(conn.execute(
        "SELECT e.id, e.kind, e.target_bot, e.state, e.attempt, e.thread_id, e.exit_code, e.payload_path, e.result_path,"
        " e.created_at, e.finished_at, d.reason FROM events e LEFT JOIN dead_letters d ON d.event_id = e.id"
        " WHERE e.payload_path IS NOT NULL ORDER BY e.created_at DESC, e.rowid DESC LIMIT ?",
        (limit,),
    ))


def recent_turns(conn: sqlite3.Connection, limit: int = 30) -> list[dict]:
    return _rows(conn.execute(
        "SELECT id, council, thread_id, state, stage, calls, prompt_tokens, completion_tokens, gate, error, started_at, finished_at"
        " FROM council_turns ORDER BY started_at DESC, rowid DESC LIMIT ?",
        (limit,),
    ))


def turn_stages(conn: sqlite3.Connection, turn_id: str) -> list[dict]:
    return _rows(conn.execute(
        "SELECT stage, seat, model, output, state, tries FROM turn_stages WHERE turn_id = ? ORDER BY stage, seat",
        (turn_id,),
    ))


def turn_totals(conn: sqlite3.Connection) -> dict:
    row = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(calls), 0), COALESCE(SUM(prompt_tokens + completion_tokens), 0) FROM council_turns"
    ).fetchone()
    return {"turns": row[0], "calls": row[1], "tokens": row[2]}


def workspaces(conn: sqlite3.Connection) -> list[dict]:
    return _rows(conn.execute("SELECT slug, title, state, deadline FROM workspaces ORDER BY slug"))


def inbox(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return _rows(conn.execute("SELECT id, kind, text, status, workspace FROM inbox_items ORDER BY rowid DESC LIMIT ?", (limit,)))


def gates(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return _rows(conn.execute("SELECT command, exit_code, failure_signature, created_at FROM gate_runs ORDER BY created_at DESC LIMIT ?", (limit,)))


def ledger_count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM owner_ledger WHERE valid_to IS NULL").fetchone()[0]
