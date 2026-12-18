"""Record one harness check run. An exit other than 0 or 10 spends nothing."""

import sqlite3

from orchestrator.db.cell import cell
from orchestrator.db.ids import new_id


def record_result(conn: sqlite3.Connection, milestone: str, check_id: str, command: str, code: int, now: str) -> dict:
    if code not in (0, 10):
        return {"spent": False, "seen_red_at": None}
    row = conn.execute("SELECT seen_red_at, ever_failed_on_build FROM checks WHERE id = ?", (check_id,)).fetchone()
    seen = now if code == 10 else None
    failed = 1 if code == 10 else 0
    if row is None:
        conn.execute(
            "INSERT INTO checks (id, milestone, kind, raised_by, claim, command, seen_red_at, ever_failed_on_build, last_result)"
            " VALUES (?, ?, 'harness', 'daemon', ?, ?, ?, ?, ?)",
            (check_id, milestone, check_id, command, seen, failed, str(code)),
        )
    else:
        prior = cell(row, "seen_red_at", 0)
        already = cell(row, "ever_failed_on_build", 1) or 0
        conn.execute(
            "UPDATE checks SET last_result = ?, seen_red_at = ?, ever_failed_on_build = ? WHERE id = ?",
            (str(code), prior or seen, 1 if failed or already else 0, check_id),
        )
    conn.execute(
        "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at) VALUES (?, ?, 1, ?, ?, ?, ?)",
        (new_id(), milestone, command, code, f"checks/{check_id}.log", now),
    )
    stored = conn.execute("SELECT seen_red_at FROM checks WHERE id = ?", (check_id,)).fetchone()
    return {"spent": True, "seen_red_at": cell(stored, "seen_red_at", 0)}
