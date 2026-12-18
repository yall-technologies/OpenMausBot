"""One job: read and write the fix-path tables."""

import sqlite3

from orchestrator.db.ids import new_id


def case_by_id(conn, case_id: str):
    return conn.execute("SELECT * FROM eval_cases WHERE id = ?", (case_id,)).fetchone()


def insert_case(conn, *, case_id: str, born_from: str, role: str, file: str, sha256: str, held_out: int, now: str) -> None:
    conn.execute(
        "INSERT INTO eval_cases (id, born_from, role, file, sha256, held_out, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (case_id, born_from, role, file, sha256, held_out, now),
    )
    conn.execute("INSERT INTO eval_failures (case_id, runs) VALUES (?, 0)", (case_id,))


def bump_failure(conn, case_id: str) -> None:
    conn.execute("UPDATE eval_failures SET runs = runs + 1 WHERE case_id = ?", (case_id,))


def list_cases(conn) -> list:
    return list(conn.execute(
        "SELECT eval_cases.id, eval_cases.role, eval_cases.file, eval_cases.held_out, eval_cases.created_at,"
        " eval_failures.runs AS failures FROM eval_cases JOIN eval_failures ON eval_failures.case_id = eval_cases.id"
    ))


def insert_run(conn, *, suite: str, git_sha: str, passed: int, total: int, output_path: str, now: str, experiment: str) -> str:
    run_id = new_id()
    conn.execute(
        "INSERT INTO eval_runs (id, suite, git_sha, passed, total, output_path, created_at, phoenix_experiment_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (run_id, suite, git_sha, passed, total, output_path, now, experiment),
    )
    return run_id


def cause_evidence(conn, cause_id: str) -> str | None:
    row = conn.execute("SELECT evidence_json FROM root_causes WHERE id = ?", (cause_id,)).fetchone()
    return None if row is None else row["evidence_json"]


def insert_improvement(conn, row: dict) -> str:
    improvement_id = new_id()
    conn.execute(
        "INSERT INTO improvements (id, root_cause_id, complaint_id, kind, target_path, diff_path, case_id,"
        " proposer, reviewer, status, run_before, source, adds_step, removal_considered, parking_considered, held_for)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'proposed', ?, ?, ?, ?, ?, ?)",
        (
            improvement_id, row.get("root_cause_id"), row.get("complaint_id"), row["kind"], row["target_path"],
            row["diff_path"], row["case_id"], row["proposer"], row.get("reviewer"), row.get("run_before"),
            row["source"], row["adds_step"], row.get("removal_considered"), row.get("parking_considered"),
            row.get("held_for"),
        ),
    )
    return improvement_id


def get_improvement(conn, improvement_id: str):
    return conn.execute("SELECT * FROM improvements WHERE id = ?", (improvement_id,)).fetchone()


def set_run_after(conn, improvement_id: str, run_id: str, score_before: str, score_after: str) -> None:
    conn.execute(
        "UPDATE improvements SET run_after = ?, score_before = ?, score_after = ? WHERE id = ?",
        (run_id, score_before, score_after, improvement_id),
    )


def set_status(conn, improvement_id: str, status: str, *, now: str, reason: str | None = None, commit_sha: str | None = None, held_for: str | None = None) -> None:
    if status == "trial":
        conn.execute(
            "UPDATE improvements SET status = 'trial', trial_started_at = ?, commit_sha = ?, reason = ? WHERE id = ?",
            (now, commit_sha, reason, improvement_id),
        )
        return
    conn.execute(
        "UPDATE improvements SET status = ?, decided_at = ?, reason = ?, commit_sha = COALESCE(?, commit_sha), held_for = COALESCE(?, held_for) WHERE id = ?",
        (status, now, reason, commit_sha, held_for, improvement_id),
    )


def trial_on_path(conn, target_path: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM improvements WHERE target_path = ? AND status = 'trial'",
        (target_path,),
    ).fetchone()[0]


def set_uses(conn, improvement_id: str, uses: int) -> None:
    conn.execute("UPDATE improvements SET uses = ? WHERE id = ?", (uses, improvement_id))


def insert_shadow(conn, *, improvement_id: str, messages: int, live_score: float, candidate_score: float, won: int, now: str) -> str:
    shadow_id = new_id()
    conn.execute(
        "INSERT INTO shadow_runs (id, improvement_id, messages, live_score, candidate_score, won, delivered, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
        (shadow_id, improvement_id, messages, live_score, candidate_score, won, now),
    )
    return shadow_id


def shadow_won(conn, improvement_id: str) -> bool:
    row = conn.execute(
        "SELECT won FROM shadow_runs WHERE improvement_id = ? ORDER BY created_at DESC LIMIT 1",
        (improvement_id,),
    ).fetchone()
    return bool(row and row["won"] == 1)


def insert_metrics(conn, role: str, day: str, first_pass: float, owner_right: float, recall: float) -> None:
    conn.execute(
        "INSERT INTO role_metrics (role, day, first_pass, owner_right, recall) VALUES (?, ?, ?, ?, ?)",
        (role, day, first_pass, owner_right, recall),
    )


def metric_averages(conn, role: str, start: str, end: str) -> dict:
    rows = list(conn.execute(
        "SELECT first_pass, owner_right, recall FROM role_metrics WHERE role = ? AND day >= ? AND day < ?",
        (role, start, end),
    ))
    if not rows:
        return {"first_pass": 0.0, "owner_right": 0.0, "recall": 0.0}
    count = len(rows)
    return {key: sum(row[key] for row in rows) / count for key in ("first_pass", "owner_right", "recall")}


def insert_complaint(conn, *, words: str, improvement_id: str | None) -> str:
    complaint_id = new_id()
    conn.execute(
        "INSERT INTO complaints (id, words, status, improvement_id) VALUES (?, ?, 'open', ?)",
        (complaint_id, words, improvement_id),
    )
    return complaint_id


def fix_complaint(conn, complaint_id: str) -> None:
    conn.execute("UPDATE complaints SET status = 'fixed', improvement_id = improvement_id WHERE id = ?", (complaint_id,))


def reverted_count(conn, root_cause_id: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM improvements WHERE root_cause_id = ? AND status = 'reverted'",
        (root_cause_id,),
    ).fetchone()[0]


def insert_work_item(conn, item_id: str, size: str, first_passed: int, body: str) -> None:
    conn.execute(
        "INSERT INTO work_items (id, size, first_passed, body) VALUES (?, ?, ?, ?)",
        (item_id, size, first_passed, body),
    )


def work_item(conn, item_id: str):
    return conn.execute("SELECT * FROM work_items WHERE id = ?", (item_id,)).fetchone()


def procedure_for(conn, item_id: str):
    return conn.execute("SELECT * FROM procedures WHERE item_id = ?", (item_id,)).fetchone()


def insert_procedure(conn, item_id: str, size: str, source: str, body: str, now: str) -> str:
    procedure_id = new_id()
    conn.execute(
        "INSERT INTO procedures (id, item_id, size, source, body, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (procedure_id, item_id, size, source, body, now),
    )
    return procedure_id


def run_score(conn, run_id: str) -> dict:
    row = conn.execute("SELECT passed, total FROM eval_runs WHERE id = ?", (run_id,)).fetchone()
    return {"passed": row["passed"], "total": row["total"]}


def set_reviewer(conn, improvement_id: str, reviewer: str) -> None:
    conn.execute("UPDATE improvements SET reviewer = ? WHERE id = ?", (reviewer, improvement_id))


def case_role(conn, case_id: str) -> str:
    return conn.execute("SELECT role FROM eval_cases WHERE id = ?", (case_id,)).fetchone()["role"]
