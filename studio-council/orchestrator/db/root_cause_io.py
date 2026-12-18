"""One job: read and write the root-cause tables."""

import json
import sqlite3

from orchestrator.db.ids import new_id

TOOL_DEATHS = ("timeout", "missing binary", "network", "rate limit", "jail denial", "exit_before_tests")


def failure(conn: sqlite3.Connection, failure_ref: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM open_failures WHERE failure_ref = ?", (failure_ref,)).fetchone()
    if row is None:
        raise KeyError(failure_ref)
    return row


def gate(conn: sqlite3.Connection, failure_ref: str) -> sqlite3.Row | None:
    return conn.execute("SELECT failure_signature, exit_code FROM gate_runs WHERE id = ?", (failure_ref,)).fetchone()


def bad_steps(conn: sqlite3.Connection, item_id: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM step_runs WHERE item_id = ? AND status IN ('skipped', 'out_of_order')",
        (item_id,),
    ).fetchone()[0]


def coverage_missing(conn: sqlite3.Connection, workspace: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM v_coverage_missing WHERE workspace = ?", (workspace,)).fetchone()[0]


def check_count(conn: sqlite3.Connection, milestone_id: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM checks WHERE milestone = ?", (milestone_id,)).fetchone()[0]


def memory_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return list(conn.execute("SELECT id, body, trust FROM organizational_memory"))


def brief(conn: sqlite3.Connection, item_id: str) -> sqlite3.Row:
    return conn.execute("SELECT * FROM briefs WHERE item_id = ?", (item_id,)).fetchone()


def owner_verdict(conn: sqlite3.Connection, item_id: str) -> str | None:
    row = conn.execute(
        "SELECT verdict FROM owner_verdicts WHERE target_id = ? ORDER BY created_at DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    return None if row is None else row["verdict"]


def locked_passed(conn: sqlite3.Connection, milestone_id: str) -> bool:
    rows = conn.execute("SELECT exit_code FROM gate_runs WHERE milestone = ?", (milestone_id,)).fetchall()
    return bool(rows) and all(row["exit_code"] == 0 for row in rows)


def mark_miss(conn: sqlite3.Connection, event_id: str, now: str) -> None:
    conn.execute(
        "UPDATE recall_log SET outcome = 'miss', judged_at = ? WHERE event_id = ?",
        (now, event_id),
    )


def insert_cause(conn, *, kind: str, failure_ref: str, workspace: str, role: str, tag: str, method: str, evidence: dict, now: str) -> str:
    cause_id = new_id()
    conn.execute(
        "INSERT INTO root_causes (id, failure_kind, failure_ref, workspace, role, tag, method, evidence_json, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cause_id, kind, failure_ref, workspace, role, tag, method, json.dumps(evidence), now),
    )
    return cause_id


def insert_escalation(conn, workspace: str, milestone: str, now: str) -> str:
    escalation_id = new_id()
    conn.execute(
        "INSERT INTO escalations (id, workspace, milestone, reason, kind, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (escalation_id, workspace, milestone, "unknown root cause", "andy", now),
    )
    return escalation_id


def insert_lesson(conn, text: str, workspace: str, now: str) -> str:
    lesson_id = new_id()
    conn.execute(
        "INSERT INTO organizational_memory (id, kind, title, body, workspace, trust, created_at)"
        " VALUES (?, 'lesson', 'gap', ?, ?, 'unproven', ?)",
        (lesson_id, text, workspace, now),
    )
    return lesson_id


def tags_since(conn, since: str) -> list[str]:
    return [row["tag"] for row in conn.execute("SELECT tag FROM root_causes WHERE created_at >= ?", (since,))]


def trigger_exists(conn, since: str) -> bool:
    return conn.execute(
        "SELECT COUNT(*) FROM reaudit_triggers WHERE name = 'cause_not_found' AND created_at >= ?",
        (since,),
    ).fetchone()[0] > 0


def pending_replays(conn, failure_ref: str) -> int:
    ran = conn.execute("SELECT COUNT(*) FROM replays WHERE failure_ref = ?", (failure_ref,)).fetchone()[0]
    waiting = conn.execute(
        "SELECT COUNT(*) FROM replay_queue WHERE failure_ref = ?", (failure_ref,)
    ).fetchone()[0]
    return ran + waiting


def enqueue_replay(conn, failure_ref: str, change_json: str, now: str) -> str:
    queued = new_id()
    conn.execute(
        "INSERT INTO replay_queue (id, failure_ref, change_json, created_at) VALUES (?, ?, ?, ?)",
        (queued, failure_ref, change_json, now),
    )
    return queued


def insert_replay(conn, failure_ref: str, changed: str, before: str, after: str, worktree: str, now: str) -> str:
    replay_id = new_id()
    conn.execute(
        "INSERT INTO replays (id, failure_ref, changed, before_result, after_result, worktree, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (replay_id, failure_ref, changed, before, after, worktree, now),
    )
    return replay_id


def cause_row(conn, failure_ref: str):
    return conn.execute(
        "SELECT failure_ref, tag, method, evidence_json, created_at FROM root_causes WHERE failure_ref = ?",
        (failure_ref,),
    ).fetchone()


def failure_worktree(conn, failure_ref: str):
    row = conn.execute(
        "SELECT worktree FROM open_failures WHERE failure_ref = ?", (failure_ref,)
    ).fetchone()
    return None if row is None else row["worktree"]


def insert_trigger(conn, detail: str, now: str) -> None:
    conn.execute(
        "INSERT INTO reaudit_triggers (id, name, detail, created_at) VALUES (?, 'cause_not_found', ?, ?)",
        (new_id(), detail, now),
    )
