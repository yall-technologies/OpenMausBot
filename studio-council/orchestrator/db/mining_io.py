"""One job: read and write the night-mining tables."""


def insert_turn(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO transcript_turns (id, thread_id, call_id, speaker, to_bot, text, text_corrected,"
        " spoken, audio_path, said_at, source_id, delivered) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row.get("thread_id"), row.get("call_id"), row["speaker"], row.get("to_bot"),
            row["text"], row.get("text_corrected"), row.get("spoken", 0), row.get("audio_path"),
            row["said_at"], row.get("source_id"), row.get("delivered", "yes"),
        ),
    )


def turns(conn) -> list:
    return list(conn.execute("SELECT * FROM transcript_turns ORDER BY said_at, id"))


def insert_taxonomy(conn, cause: str, meaning: str, now: str, example: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO failure_taxonomy (cause, meaning, added_at, first_example) VALUES (?, ?, ?, ?)",
        (cause, meaning, now, example),
    )


def has_improvement(conn, case_id: str) -> bool:
    return conn.execute("SELECT 1 FROM improvements WHERE case_id = ?", (case_id,)).fetchone() is not None


def insert_moment(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO mined_moments (id, turn_id, trigger, original_turn_id, quote, cause, family_of,"
        " ledger_id, case_id, mined_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row["turn_id"], row["trigger"], row.get("original_turn_id"), row.get("quote"),
            row.get("cause"), row.get("family_of"), row.get("ledger_id"), row.get("case_id"), row["mined_at"],
        ),
    )


def moments(conn) -> list:
    return list(conn.execute("SELECT * FROM mined_moments ORDER BY mined_at, id"))


def insert_rule(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO rules_registry (id, file, locator, kind, text, source_ledger_id) VALUES (?, ?, ?, ?, ?, ?)",
        (row["id"], row["file"], row["locator"], row["kind"], row["text"], row.get("source_ledger_id")),
    )


def loaded_rules(conn) -> list:
    return list(conn.execute(
        "SELECT rules_registry.* FROM rules_registry JOIN owner_ledger ON owner_ledger.id = rules_registry.source_ledger_id"
        " WHERE owner_ledger.valid_to IS NULL"
    ))


def unloaded_rules(conn) -> list:
    return list(conn.execute(
        "SELECT rules_registry.id FROM rules_registry LEFT JOIN owner_ledger"
        " ON owner_ledger.id = rules_registry.source_ledger_id"
        " WHERE rules_registry.source_ledger_id IS NULL OR owner_ledger.valid_to IS NOT NULL"
    ))


def correction_case(conn, ledger_id: str) -> str:
    return conn.execute(
        "SELECT case_id FROM corrections_log WHERE ledger_id = ?",
        (ledger_id,),
    ).fetchone()["case_id"]


def set_family(conn, moment_id: str, family_id: str) -> None:
    conn.execute(
        "UPDATE mined_moments SET family_of = ? WHERE id = ?",
        (family_id, moment_id),
    )


def insert_correction(conn, row_id: str, ledger_id: str, found: int, fixed: int, case_id: str, now: str) -> None:
    conn.execute(
        "INSERT INTO corrections_log (id, ledger_id, hits_found, hits_fixed, case_id, closed_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, ledger_id, found, fixed, case_id, now if fixed == found else None),
    )


def obligations(conn) -> list:
    return list(conn.execute(
        "SELECT id, kind, quote FROM owner_ledger WHERE valid_to IS NULL"
        " AND kind IN ('decision', 'principle', 'correction', 'ask')"
    ))


def item_mentions(conn, needle: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM inbox_items WHERE id = ? OR instr(text, ?) > 0"
        " UNION SELECT 1 FROM milestones WHERE instr(title, ?) > 0 LIMIT 1",
        (needle, needle, needle),
    ).fetchone()
    return row is not None


def inbox_without_quote(conn) -> list:
    return list(conn.execute(
        "SELECT message_id, text, created_at FROM inbox_raw WHERE NOT EXISTS ("
        " SELECT 1 FROM owner_ledger WHERE valid_to IS NULL AND length(quote) > 0"
        " AND instr(lower(inbox_raw.text), lower(owner_ledger.quote)) > 0)"
    ))


def quote_covers(conn, quote: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM owner_ledger WHERE valid_to IS NULL AND lower(quote) = lower(?) LIMIT 1",
        (quote,),
    ).fetchone()
    return row is not None


def insert_playbook(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO playbooks (signature, detect, fix_steps, root_cause, standard_change, uses, last_used)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            row["signature"], row["detect"], row["fix_steps"], row["root_cause"],
            row["standard_change"], row.get("uses", 0), row.get("last_used"),
        ),
    )


def playbook(conn, signature: str):
    return conn.execute("SELECT * FROM playbooks WHERE signature = ?", (signature,)).fetchone()


def set_playbook_steps(conn, signature: str, steps: str, now: str) -> None:
    conn.execute(
        "UPDATE playbooks SET fix_steps = ?, uses = uses + 1, last_used = ? WHERE signature = ?",
        (steps, now, signature),
    )


def table_exists(conn, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone() is not None


def memory_counts(conn) -> dict:
    def count(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

    came_back = conn.execute(
        "SELECT COUNT(*) FROM owner_ledger AS correction WHERE correction.kind = 'correction'"
        " AND correction.valid_to IS NULL AND EXISTS ("
        " SELECT 1 FROM inbox_raw WHERE inbox_raw.created_at > correction.said_at"
        " AND instr(lower(inbox_raw.text), lower(correction.quote)) > 0)"
    ).fetchone()[0]
    two_answers = conn.execute(
        "SELECT COUNT(*) FROM (SELECT source_id FROM transcript_turns WHERE source_id IS NOT NULL"
        " AND speaker != 'owner' AND delivered = 'yes' GROUP BY source_id HAVING COUNT(*) >= 2)"
    ).fetchone()[0]
    return {
        "logged": count("SELECT COUNT(*) FROM owner_ledger"),
        "replaced": count("SELECT COUNT(*) FROM owner_ledger WHERE valid_to IS NOT NULL"),
        "corrections": count("SELECT COUNT(*) FROM owner_ledger WHERE kind = 'correction' AND valid_to IS NULL"),
        "came_back": came_back,
        "two_answers": two_answers,
        "rules_none": count(
            "SELECT COUNT(*) FROM rules_registry LEFT JOIN owner_ledger"
            " ON owner_ledger.id = rules_registry.source_ledger_id"
            " WHERE rules_registry.source_ledger_id IS NULL OR owner_ledger.valid_to IS NOT NULL"
        ),
        "repeated": count("SELECT COUNT(*) FROM mined_moments"),
        "stale": count("SELECT COUNT(*) FROM grounding_log WHERE failed_check = 'stale'") if table_exists(conn, "grounding_log") else None,
        "ideas_asked": count("SELECT COUNT(*) FROM idea_lookups") if table_exists(conn, "idea_lookups") else None,
        "misses": count("SELECT COUNT(*) FROM idea_lookups WHERE was_miss = 1") if table_exists(conn, "idea_lookups") else None,
    }
