"""One job: read and write the night-run rows."""

import json

from orchestrator.db.insert_workspace import insert_workspace


def ensure_night(conn, path: str, branch: str, now: str) -> str:
    row = conn.execute("SELECT slug FROM workspaces WHERE slug = 'nightrun'").fetchone()
    if row is None:
        insert_workspace(conn, "nightrun", "Night run", "local night", path, branch, now)
        conn.execute(
            "INSERT INTO milestones (id, workspace, seq, title) VALUES ('nightms', 'nightrun', 1, 'night')"
        )
    return "nightms"


def stage_row(conn, attempt: int, step: int):
    return conn.execute(
        "SELECT id, state, finished_at FROM events WHERE workspace = 'nightrun' AND milestone = 'nightms'"
        " AND kind = 'audit' AND attempt = ? AND step_seq = ?",
        (attempt, step),
    ).fetchone()


def claim_stage(conn, attempt: int, step: int, now: str) -> None:
    found = stage_row(conn, attempt, step)
    if found is None:
        conn.execute(
            "INSERT INTO events (id, workspace, milestone, kind, attempt, step_seq, state, created_at)"
            " VALUES (?, 'nightrun', 'nightms', 'audit', ?, ?, 'claimed', ?)",
            (f"night-{attempt}-{step}", attempt, step, now),
        )
        return
    conn.execute(
        "UPDATE events SET state = 'claimed' WHERE id = ? AND state != 'done'",
        (found["id"],),
    )


def finish_stage(conn, attempt: int, step: int, now: str, result_path: str) -> None:
    conn.execute(
        "UPDATE events SET state = 'done', finished_at = ?, result_path = ? WHERE workspace = 'nightrun'"
        " AND kind = 'audit' AND attempt = ? AND step_seq = ?",
        (now, result_path, attempt, step),
    )


def queued_build(conn):
    return conn.execute(
        "SELECT id FROM events WHERE kind = 'work_order' AND state = 'queued' LIMIT 1"
    ).fetchone()


def owner_message_since(conn, started_at: str):
    return conn.execute(
        "SELECT message_id FROM inbox_raw WHERE created_at >= ? LIMIT 1",
        (started_at,),
    ).fetchone()


def untagged(conn) -> list[str]:
    rows = conn.execute(
        "SELECT failure_ref FROM open_failures WHERE failure_ref NOT IN (SELECT failure_ref FROM root_causes)"
    ).fetchall()
    return [row["failure_ref"] for row in rows]


def failure_exists(conn, failure_ref: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM open_failures WHERE failure_ref = ?",
        (failure_ref,),
    ).fetchone() is not None


def plant_failure(conn, spec: dict, worktree: str, now: str) -> None:
    ref = spec["ref"]
    if failure_exists(conn, ref):
        return
    insert_workspace(conn, ref, ref, spec["text"], worktree, f"canary-{ref}", now)
    milestone = ref + "ms"
    conn.execute(
        "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, ?, 1, ?)",
        (milestone, ref, ref),
    )
    conn.execute(
        "INSERT INTO events (id, workspace, milestone, kind, created_at) VALUES (?, ?, ?, 'gate', ?)",
        (ref + "ev", ref, milestone, now),
    )
    conn.execute(
        "INSERT INTO open_failures (failure_kind, failure_ref, workspace, item_id, milestone_id, role,"
        " worktree, event_id, text, created_at) VALUES ('gate', ?, ?, ?, ?, 'engineering', ?, ?, ?, ?)",
        (ref, ref, ref + "item", milestone, worktree, ref + "ev", spec["text"], now),
    )
    conn.execute(
        "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, failure_signature, created_at)"
        " VALUES (?, ?, 1, 'check', 1, ?, ?, ?)",
        (ref, milestone, worktree + "/out.txt", spec["signature"], now),
    )
    if spec["skipped"]:
        conn.execute(
            "INSERT INTO step_runs (id, workspace, item_id, step, status, started_at) VALUES (?, ?, ?, 6, 'skipped', ?)",
            (ref + "step", ref, ref + "item", now),
        )
    if spec["with_check"]:
        conn.execute(
            "INSERT INTO checks (id, milestone, kind, raised_by, claim, command) VALUES (?, ?, 'acceptance', 'owner', ?, 'check')",
            (ref + "check", milestone, spec["text"]),
        )
    conn.execute(
        "INSERT INTO briefs (id, item_id, returned_ids, intent_missing, body, model, owner_words)"
        " VALUES (?, ?, '[]', '[]', ?, 'hands-a', ?)",
        (ref + "brief", ref + "item", spec["text"], spec["text"]),
    )
    conn.execute(
        "INSERT INTO recall_log (id, event_id, query, returned_ids) VALUES (?, ?, ?, '[]')",
        (ref + "recall", ref + "ev", spec["text"]),
    )
    if spec["memory"]:
        conn.execute(
            "INSERT INTO organizational_memory (id, kind, title, body, workspace, trust, created_at)"
            " VALUES (?, 'lesson', 'planted', ?, ?, 'proven', ?)",
            (ref + "mem", spec["text"], ref, now),
        )


def pack_parts(conn, role: str) -> dict:
    failures = conn.execute(
        "SELECT open_failures.text AS text, root_causes.id AS cause_id FROM open_failures"
        " LEFT JOIN root_causes ON root_causes.failure_ref = open_failures.failure_ref"
        " WHERE open_failures.role = ?",
        (role,),
    ).fetchall()
    recalls = conn.execute(
        "SELECT recall_log.id AS id, recall_log.query AS query FROM recall_log"
        " JOIN open_failures ON open_failures.event_id = recall_log.event_id WHERE open_failures.role = ?",
        (role,),
    ).fetchall()
    verdicts = conn.execute(
        "SELECT owner_verdicts.id AS id, owner_verdicts.words AS words, owner_verdicts.verdict AS verdict"
        " FROM owner_verdicts JOIN open_failures ON open_failures.item_id = owner_verdicts.target_id"
        " WHERE open_failures.role = ?",
        (role,),
    ).fetchall()
    complaints = conn.execute(
        "SELECT id, words, times_said FROM complaints WHERE about = ?",
        (role,),
    ).fetchall()
    return {"failures": failures, "recalls": recalls, "verdicts": verdicts, "complaints": complaints}


def complaint_times(conn) -> dict[str, int]:
    rows = conn.execute("SELECT id, times_said FROM complaints").fetchall()
    return {row["id"]: row["times_said"] for row in rows}


def procedure_rows(conn) -> list:
    return list(conn.execute("SELECT kind, version, steps_json, updated_at FROM procedures ORDER BY kind, version"))


def recall_rows(conn) -> list:
    return list(conn.execute("SELECT id, query, returned_ids, outcome FROM recall_log ORDER BY id"))


def memory_counts(conn) -> list:
    return list(conn.execute("SELECT ifnull(trust, 'none') AS trust, COUNT(*) AS n FROM organizational_memory GROUP BY trust"))


def route_counts(conn) -> dict:
    row = conn.execute(
        "SELECT COUNT(*) AS n, SUM(CASE WHEN outcome = 'pass_first' THEN 1 ELSE 0 END) AS passed FROM route_log"
    ).fetchone()
    return {"n": row["n"], "pass_first": row["passed"] or 0}


def distill_rows(conn) -> list:
    return list(conn.execute(
        "SELECT milestones.id AS id, milestones.workspace AS role, milestones.title AS title"
        " FROM milestones WHERE (SELECT exit_code FROM gate_runs WHERE milestone = milestones.id"
        " ORDER BY created_at LIMIT 1) = 0"
    ))


def report_numbers(conn) -> dict:
    complaints = conn.execute("SELECT COUNT(*) AS n FROM complaints WHERE status = 'open'").fetchone()["n"]
    causes = conn.execute("SELECT tag, COUNT(*) AS n FROM root_causes GROUP BY tag").fetchall()
    improvements = conn.execute("SELECT COUNT(*) AS n FROM improvements").fetchone()["n"]
    return {
        "open_complaints": complaints,
        "causes": {row["tag"]: row["n"] for row in causes},
        "improvements": improvements,
    }


def cause_tag(conn, failure_ref: str) -> str | None:
    row = conn.execute(
        "SELECT tag FROM root_causes WHERE failure_ref = ? ORDER BY created_at DESC LIMIT 1",
        (failure_ref,),
    ).fetchone()
    return None if row is None else row["tag"]


def dumps(rows) -> str:
    return json.dumps([dict(row) for row in rows])
