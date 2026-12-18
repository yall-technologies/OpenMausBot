"""One job: the read-only rows the phone line is allowed to open."""


def workspace_status(conn, slug: str | None) -> str:
    if slug:
        row = conn.execute("SELECT slug, state FROM workspaces WHERE slug = ?", (slug,)).fetchone()
        return "missing" if row is None else f"{row['slug']} {row['state']}"
    rows = conn.execute("SELECT slug, state FROM workspaces ORDER BY slug").fetchall()
    return ", ".join(f"{row['slug']} {row['state']}" for row in rows) or "no workspaces"


def audit_path(conn, audit_id: str) -> str | None:
    row = conn.execute("SELECT report_path FROM audits WHERE id = ?", (audit_id,)).fetchone()
    return None if row is None else row["report_path"]


def insert_pass(conn, message_id: str, text: str, when: str) -> None:
    conn.execute(
        "INSERT INTO inbox_raw (message_id, text, created_at) VALUES (?, ?, ?)",
        (message_id, text, when),
    )
    conn.execute(
        "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens)"
        " VALUES (?, ?, 'ceo', ?, '[]', 1)",
        (message_id + "-pack", message_id, when),
    )
    conn.execute(
        "INSERT INTO grounding_log (id, pack_id, replied_at, result) VALUES (?, ?, ?, 'passed')",
        (message_id + "-log", message_id + "-pack", when),
    )


def insert_approval(conn, words: str, when: str, link: str) -> str:
    from orchestrator.db.ids import new_id
    approval_id = new_id()
    conn.execute(
        "INSERT INTO approvals (id, change, owner_words_or_link, at) VALUES (?, 'deploy', ?, ?)",
        (approval_id, f"{words} {link}", when),
    )
    return approval_id
