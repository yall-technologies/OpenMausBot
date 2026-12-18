"""One job: read the verified pairs the nightly export is allowed to keep."""


def verified_steps(conn) -> list:
    return list(conn.execute(
        "SELECT item_id, workspace FROM step_runs WHERE step = 11 AND status = 'done'"
    ))


def verdict(conn, item_id: str) -> str | None:
    row = conn.execute(
        "SELECT verdict FROM owner_verdicts WHERE target_id = ? ORDER BY created_at DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    return None if row is None else row["verdict"]


def cause_tags(conn, workspace: str) -> list[str]:
    return [row["tag"] for row in conn.execute(
        "SELECT tag FROM root_causes WHERE workspace = ? ORDER BY created_at",
        (workspace,),
    )]


def passed_first(conn, workspace: str) -> bool:
    row = conn.execute(
        "SELECT gate_runs.exit_code AS exit_code FROM gate_runs"
        " JOIN milestones ON milestones.id = gate_runs.milestone"
        " WHERE milestones.workspace = ? ORDER BY gate_runs.created_at LIMIT 1",
        (workspace,),
    ).fetchone()
    return bool(row and row["exit_code"] == 0)


def brief_text(conn, item_id: str) -> str:
    row = conn.execute("SELECT body FROM briefs WHERE item_id = ? ORDER BY id LIMIT 1", (item_id,)).fetchone()
    return "" if row is None else row["body"]
