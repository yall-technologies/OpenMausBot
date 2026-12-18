"""One job: read and write local-audit rows."""


def pause(conn, slug: str) -> None:
    conn.execute(
        "INSERT INTO system_controls (key, value) VALUES (?, '1') ON CONFLICT(key) DO UPDATE SET value = '1'",
        (f"paused.{slug}",),
    )


def paused(conn, slug: str) -> bool:
    row = conn.execute("SELECT value FROM system_controls WHERE key = ?", (f"paused.{slug}",)).fetchone()
    return row is not None and row["value"] == "1"


def clear_pause(conn, slug: str) -> None:
    conn.execute("UPDATE system_controls SET value = '0' WHERE key = ?", (f"paused.{slug}",))


def count_audits(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM audits").fetchone()[0]


def insert_audit(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO audits (id, workspace, started_by, trigger, state, cause_id, report_path, started_at, ended_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row.get("workspace"), row["started_by"], row["trigger"], row["state"],
            row.get("cause_id"), row.get("report_path"), row["started_at"], row.get("ended_at"),
        ),
    )


def latest_trigger(conn, trigger: str):
    return conn.execute(
        "SELECT id, state FROM audits WHERE trigger = ? ORDER BY started_at DESC LIMIT 1",
        (trigger,),
    ).fetchone()


def running_trigger(conn, trigger: str):
    return conn.execute(
        "SELECT id FROM audits WHERE trigger = ? AND state = 'running'",
        (trigger,),
    ).fetchone()


def open_audit(conn, workspace: str):
    return conn.execute(
        "SELECT * FROM audits WHERE workspace IS ? AND state = 'running' ORDER BY started_at DESC LIMIT 1",
        (workspace,),
    ).fetchone()


def audit(conn, audit_id: str):
    return conn.execute("SELECT * FROM audits WHERE id = ?", (audit_id,)).fetchone()


def set_audit(conn, audit_id: str, state: str, ended_at: str | None) -> None:
    conn.execute("UPDATE audits SET state = ?, ended_at = ? WHERE id = ?", (state, ended_at, audit_id))


def workspaces(conn) -> list[str]:
    return [row["slug"] for row in conn.execute("SELECT slug FROM workspaces ORDER BY slug")]


def workspace_exists(conn, slug: str) -> bool:
    return conn.execute("SELECT 1 FROM workspaces WHERE slug = ?", (slug,)).fetchone() is not None


def last_intake(conn) -> str | None:
    row = conn.execute(
        "SELECT workspace FROM events WHERE kind = 'intake' AND workspace IS NOT NULL ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    return None if row is None else row["workspace"]


def last_failure(conn) -> str | None:
    row = conn.execute(
        "SELECT workspace FROM open_failures WHERE workspace IS NOT NULL ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    return None if row is None else row["workspace"]


def timeline(conn, workspace: str) -> list:
    return list(conn.execute(
        "SELECT id, kind, state, created_at FROM events WHERE workspace = ? ORDER BY created_at DESC LIMIT 50",
        (workspace,),
    ))


def skipped_steps(conn, workspace: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM step_runs WHERE workspace = ? AND status IN ('skipped', 'out_of_order')",
        (workspace,),
    ).fetchone()[0]


def recent_failures(conn, workspace: str) -> list:
    return list(conn.execute(
        "SELECT gate_runs.failure_signature AS signature FROM gate_runs"
        " JOIN milestones ON milestones.id = gate_runs.milestone"
        " WHERE milestones.workspace = ? ORDER BY gate_runs.created_at DESC LIMIT 5",
        (workspace,),
    ))


def repeated_signatures(conn, since: str) -> list:
    return list(conn.execute(
        "SELECT gate_runs.failure_signature AS signature, milestones.workspace AS workspace, COUNT(*) AS n"
        " FROM gate_runs JOIN milestones ON milestones.id = gate_runs.milestone"
        " WHERE gate_runs.created_at >= ? AND gate_runs.failure_signature IS NOT NULL"
        " GROUP BY gate_runs.failure_signature, milestones.workspace HAVING COUNT(*) >= 3",
        (since,),
    ))


def wrong_pairs(conn) -> list[str]:
    rows = list(conn.execute(
        "SELECT open_failures.workspace AS workspace, owner_verdicts.verdict AS verdict"
        " FROM owner_verdicts JOIN open_failures ON open_failures.item_id = owner_verdicts.target_id"
        " ORDER BY owner_verdicts.created_at"
    ))
    by_workspace: dict[str, list[str]] = {}
    for row in rows:
        by_workspace.setdefault(row["workspace"], []).append(row["verdict"])
    return [slug for slug, verdicts in by_workspace.items() if len(verdicts) >= 2 and verdicts[-1] == "wrong" and verdicts[-2] == "wrong"]


def loud_complaints(conn) -> list:
    return list(conn.execute(
        "SELECT id, about FROM complaints WHERE times_said >= 3 AND status = 'open'"
    ))


def reaudit_names(conn) -> list[str]:
    return [row["name"] for row in conn.execute("SELECT name FROM reaudit_triggers")]


def cause_tag(conn, failure_ref: str) -> str | None:
    row = conn.execute(
        "SELECT tag FROM root_causes WHERE failure_ref = ? ORDER BY created_at DESC LIMIT 1",
        (failure_ref,),
    ).fetchone()
    return None if row is None else row["tag"]


def latest_failure_ref(conn, workspace: str) -> str | None:
    row = conn.execute(
        "SELECT failure_ref FROM open_failures WHERE workspace = ? ORDER BY created_at DESC LIMIT 1",
        (workspace,),
    ).fetchone()
    return None if row is None else row["failure_ref"]


def owner_words(conn, workspace: str) -> str:
    row = conn.execute(
        "SELECT briefs.owner_words AS words FROM briefs"
        " JOIN open_failures ON open_failures.item_id = briefs.item_id"
        " WHERE open_failures.workspace = ? ORDER BY open_failures.created_at DESC LIMIT 1",
        (workspace,),
    ).fetchone()
    return "" if row is None else row["words"]


def plan_title(conn, workspace: str) -> str:
    row = conn.execute(
        "SELECT title FROM milestones WHERE workspace = ? ORDER BY seq LIMIT 1",
        (workspace,),
    ).fetchone()
    return "" if row is None else row["title"]
