"""Merge overrides, staged release rows, and readiness lines."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def log_override(conn: sqlite3.Connection, item_kind: str, owner_words: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO merge_overrides (id, item_kind, owner_words, at) VALUES (?, ?, ?, ?)",
        (row_id, item_kind, owner_words, at),
    )
    return row_id


def overrides(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM merge_overrides ORDER BY at")


def log_release(conn: sqlite3.Connection, stage: str, bad: int, at: str, probe_exit: int, commit_sha: str, metrics: str) -> None:
    conn.execute(
        "INSERT INTO release_runs (id, stage, bad, at, probe_exit, commit_sha, metrics) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (new_id(), stage, bad, at, probe_exit, commit_sha, metrics),
    )


def releases(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM release_runs ORDER BY rowid")


def log_readiness(conn: sqlite3.Connection, line: str, passed: int, at: str) -> None:
    conn.execute(
        "INSERT INTO readiness_runs (id, line, passed, at) VALUES (?, ?, ?, ?)",
        (new_id(), line, passed, at),
    )


def add_samples(conn: sqlite3.Connection, codes: list[int], at: str) -> None:
    for code in codes:
        conn.execute(
            "INSERT INTO probe_samples (id, exit_code, at) VALUES (?, ?, ?)",
            (new_id(), int(code), at),
        )


def recent_samples(conn: sqlite3.Connection, limit: int = 100) -> list[int]:
    found = rows(conn, "SELECT exit_code FROM probe_samples ORDER BY rowid DESC LIMIT ?", (limit,))
    return [int(row["exit_code"]) for row in reversed(found)]


def claim_lane(conn: sqlite3.Connection, slug: str, lane: int, at: str) -> None:
    conn.execute(
        "INSERT INTO lane_locks (slug, lane, locked_at) VALUES (?, ?, ?)",
        (slug, lane, at),
    )


def lane_locks(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM lane_locks ORDER BY lane")


def write_verdict(conn: sqlite3.Connection, item: str | None, verdict: str, proof_sha: str, signed_by: str, signed_at: str, reasons: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO inspector_verdicts (id, item, verdict, proof_sha, signed_by, signed_at, reasons) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row_id, item, verdict, proof_sha, signed_by, signed_at, reasons),
    )
    return row_id


def verdicts(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM inspector_verdicts ORDER BY signed_at")


def write_finding(conn: sqlite3.Connection, path: str, problem: str, at: str) -> None:
    conn.execute(
        "INSERT INTO design_findings (id, path, problem, at) VALUES (?, ?, ?, ?)",
        (new_id(), path, problem, at),
    )


def findings(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM design_findings ORDER BY path")


def write_brief(conn: sqlite3.Connection, goal: str, reuse_json: str, missing_json: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO engineering_briefs (id, goal, reuse_json, missing_json, at) VALUES (?, ?, ?, ?, ?)",
        (row_id, goal, reuse_json, missing_json, at),
    )
    return row_id
