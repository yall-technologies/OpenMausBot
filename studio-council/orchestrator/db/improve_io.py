"""One job: read and write the fix-path tables."""

from pathlib import Path

from orchestrator.db.ids import new_id


def case_by_id(conn, case_id: str):
    return conn.execute("SELECT * FROM eval_cases WHERE id = ?", (case_id,)).fetchone()


def insert_case(conn, *, case_id: str, born_from: str, role: str, file: str, sha256: str, held_out: int, now: str) -> None:
    conn.execute(
        "INSERT INTO eval_cases (id, born_from, role, file, sha256, held_out, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (case_id, born_from, role, file, sha256, held_out, now),
    )


def list_cases(conn) -> list:
    return list(conn.execute(
        "SELECT id, role, file, held_out, created_at FROM eval_cases"
    ))


def output_paths(conn) -> list:
    return list(conn.execute("SELECT output_path, created_at FROM eval_runs"))


def insert_run(conn, *, suite: str, git_sha: str, passed: int, total: int, output_path: str, now: str) -> str:
    run_id = new_id()
    conn.execute(
        "INSERT INTO eval_runs (id, suite, git_sha, passed, total, output_path, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (run_id, suite, git_sha, passed, total, output_path, now),
    )
    return run_id


def cause_evidence(conn, cause_id: str) -> str | None:
    row = conn.execute("SELECT evidence_json FROM root_causes WHERE id = ?", (cause_id,)).fetchone()
    return None if row is None else row["evidence_json"]


def insert_improvement(conn, row: dict) -> str:
    improvement_id = new_id()
    conn.execute(
        "INSERT INTO improvements (id, root_cause_id, complaint_id, kind, target_path, diff_path, case_id,"
        " proposer, status, run_before, reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'proposed', ?, ?)",
        (
            improvement_id, row.get("root_cause_id"), row.get("complaint_id"), row["kind"], row["target_path"],
            row["diff_path"], row["case_id"], row["proposer"], row.get("run_before"), row.get("reason"),
        ),
    )
    return improvement_id


def get_improvement(conn, improvement_id: str):
    return conn.execute("SELECT * FROM improvements WHERE id = ?", (improvement_id,)).fetchone()


def set_run_after(conn, improvement_id: str, run_id: str) -> None:
    conn.execute("UPDATE improvements SET run_after = ? WHERE id = ?", (run_id, improvement_id))


def set_status(conn, improvement_id: str, status: str, *, now: str, reason: str | None = None, commit_sha: str | None = None) -> None:
    if status == "trial":
        conn.execute(
            "UPDATE improvements SET status = 'trial', trial_started_at = ?, commit_sha = ?, reason = ? WHERE id = ?",
            (now, commit_sha, reason, improvement_id),
        )
        return
    conn.execute(
        "UPDATE improvements SET status = ?, decided_at = ?, reason = ?, commit_sha = COALESCE(?, commit_sha) WHERE id = ?",
        (status, now, reason, commit_sha, improvement_id),
    )


def trial_on_path(conn, target_path: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM improvements WHERE target_path = ? AND status = 'trial'",
        (target_path,),
    ).fetchone()[0]


def file_uses(conn, target_path: str, since: str) -> int:
    count = 0
    for row in output_paths(conn):
        if row["created_at"] < since:
            continue
        path = Path(row["output_path"])
        if path.is_file() and target_path in path.read_text():
            count += 1
    return count


def insert_shadow(conn, *, improvement_id: str, message_id: str, live_result: str, shadow_result: str, now: str) -> str:
    shadow_id = new_id()
    conn.execute(
        "INSERT INTO shadow_runs (id, improvement_id, message_id, live_result, shadow_result, ran_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (shadow_id, improvement_id, message_id, live_result, shadow_result, now),
    )
    return shadow_id


def shadow_won(conn, improvement_id: str) -> bool:
    rows = list(conn.execute(
        "SELECT live_result, shadow_result FROM shadow_runs WHERE improvement_id = ?",
        (improvement_id,),
    ))
    if not rows:
        return False
    live_hits = sum(row["live_result"] == "hit" for row in rows)
    shadow_hits = sum(row["shadow_result"] == "hit" for row in rows)
    return shadow_hits >= live_hits


def metric_averages(conn, start: str, end: str) -> dict:
    gates = list(conn.execute(
        "SELECT exit_code FROM gate_runs WHERE created_at >= ? AND created_at < ?", (start, end),
    ))
    first = 100.0 * sum(row["exit_code"] == 0 for row in gates) / len(gates) if gates else 0.0
    verdicts = list(conn.execute(
        "SELECT verdict FROM owner_verdicts WHERE created_at >= ? AND created_at < ?", (start, end),
    ))
    good = sum(row["verdict"] == "right" for row in verdicts)
    bad = sum(row["verdict"] in ("wrong", "partly") for row in verdicts)
    owner = 100.0 * good / (good + bad) if good + bad else 0.0
    recalls = list(conn.execute(
        "SELECT outcome FROM recall_log WHERE judged_at >= ? AND judged_at < ?", (start, end),
    ))
    hits = sum(row["outcome"] == "hit" for row in recalls)
    misses = sum(row["outcome"] == "miss" for row in recalls)
    recall = 100.0 * hits / (hits + misses) if hits + misses else 0.0
    return {"first_pass": first, "owner_right": owner, "recall": recall}


def fix_complaint(conn, complaint_id: str) -> None:
    conn.execute("UPDATE complaints SET status = 'fixed' WHERE id = ?", (complaint_id,))


def reverted_count(conn, root_cause_id: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM improvements WHERE root_cause_id = ? AND status = 'reverted'",
        (root_cause_id,),
    ).fetchone()[0]


def latest_procedure(conn, kind: str):
    return conn.execute(
        "SELECT kind, version FROM procedures WHERE kind = ? ORDER BY version DESC LIMIT 1",
        (kind,),
    ).fetchone()


def insert_procedure(conn, kind: str, steps_json: str, now: str) -> str:
    current = latest_procedure(conn, kind)
    version = 1 if current is None else current["version"] + 1
    conn.execute(
        "INSERT INTO procedures (kind, version, steps_json, updated_at) VALUES (?, ?, ?, ?)",
        (kind, version, steps_json, now),
    )
    return f"{kind}:{version}"


def milestone_title(conn, milestone_id: str):
    return conn.execute("SELECT title FROM milestones WHERE id = ?", (milestone_id,)).fetchone()


def milestone_gates(conn, milestone_id: str) -> list:
    return list(conn.execute(
        "SELECT exit_code FROM gate_runs WHERE milestone = ? ORDER BY created_at",
        (milestone_id,),
    ))


def run_score(conn, run_id: str) -> dict:
    row = conn.execute("SELECT passed, total FROM eval_runs WHERE id = ?", (run_id,)).fetchone()
    return {"passed": row["passed"], "total": row["total"]}


def set_reviewer(conn, improvement_id: str, reviewer: str) -> None:
    conn.execute("UPDATE improvements SET reviewer = ? WHERE id = ?", (reviewer, improvement_id))


def case_role(conn, case_id: str) -> str:
    return conn.execute("SELECT role FROM eval_cases WHERE id = ?", (case_id,)).fetchone()["role"]
