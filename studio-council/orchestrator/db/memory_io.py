"""Read and write memory facts. Nothing here deletes a row."""

import sqlite3

from orchestrator.db.cell import cell


def insert_memory(conn, row_id: str, kind: str, title: str, body: str, owner: str, source: str, topic: str, created_at: str, trust: str) -> None:
    if not all((row_id, owner, source, topic, created_at)):
        raise ValueError("a fact needs an owner, a date, and a source")
    conn.execute(
        "INSERT INTO organizational_memory (id, kind, title, body, trust, source_ref, created_at, uses) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
        (row_id, kind, title, body, trust, source, created_at),
    )
    conn.execute(
        "INSERT INTO memory_facts (memory_id, owner, source, topic) VALUES (?, ?, ?, ?)",
        (row_id, owner, source, topic),
    )


def fact(conn, row_id: str) -> dict:
    row = conn.execute(
        "SELECT organizational_memory.id, memory_facts.owner, organizational_memory.created_at, memory_facts.source,"
        " memory_facts.replaced_by, organizational_memory.body, organizational_memory.kind"
        " FROM organizational_memory JOIN memory_facts ON memory_facts.memory_id = organizational_memory.id"
        " WHERE organizational_memory.id = ?",
        (row_id,),
    ).fetchone()
    if row is None:
        raise LookupError(row_id)
    return {
        "id": cell(row, "id", 0),
        "owner": cell(row, "owner", 1),
        "date": cell(row, "created_at", 2),
        "source": cell(row, "source", 3),
        "replaced_by": cell(row, "replaced_by", 4),
        "body": cell(row, "body", 5),
        "kind": cell(row, "kind", 6),
    }


def has_body(conn, text: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM organizational_memory WHERE body = ?",
        (text,),
    ).fetchone() is not None


def live_bodies(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT organizational_memory.id, organizational_memory.body FROM organizational_memory"
        " JOIN memory_facts ON memory_facts.memory_id = organizational_memory.id"
        " WHERE memory_facts.archived = 0 AND memory_facts.replaced_by IS NULL"
        " ORDER BY organizational_memory.created_at"
    ).fetchall()
    return [{"id": cell(row, "id", 0), "body": cell(row, "body", 1)} for row in rows]


def live_topics(conn) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT topic FROM memory_facts WHERE archived = 0"
    ).fetchall()
    return [cell(row, "topic", 0) for row in rows]


def aged_facts(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT key, checked_at, ttl_seconds FROM state_facts"
    ).fetchall()
    return [
        {"key": cell(row, "key", 0), "checked_at": cell(row, "checked_at", 1), "ttl_seconds": cell(row, "ttl_seconds", 2)}
        for row in rows
    ]


def current_with_body(conn, body: str) -> list[str]:
    rows = conn.execute(
        "SELECT memory_id FROM memory_facts WHERE archived = 0 AND replaced_by IS NULL"
        " AND memory_id IN (SELECT id FROM organizational_memory WHERE body = ?)",
        (body,),
    ).fetchall()
    return [cell(row, "memory_id", 0) for row in rows]


def current_topic(conn, topic: str) -> list[dict]:
    rows = conn.execute(
        "SELECT memory_facts.memory_id, organizational_memory.created_at FROM memory_facts"
        " JOIN organizational_memory ON organizational_memory.id = memory_facts.memory_id"
        " WHERE memory_facts.topic = ? AND memory_facts.archived = 0 AND memory_facts.replaced_by IS NULL"
        " ORDER BY organizational_memory.created_at",
        (topic,),
    ).fetchall()
    return [{"id": cell(row, "memory_id", 0), "date": cell(row, "created_at", 1)} for row in rows]


def mark_replaced(conn, old_id: str, new_id: str) -> None:
    updated = conn.execute(
        "UPDATE memory_facts SET replaced_by = ? WHERE memory_id = ? AND replaced_by IS NULL",
        (new_id, old_id),
    )
    if updated.rowcount != 1:
        raise LookupError(old_id)


def archive_fact(conn, row_id: str, archived_at: str) -> None:
    row = conn.execute("SELECT body FROM organizational_memory WHERE id = ?", (row_id,)).fetchone()
    if row is None:
        raise LookupError(row_id)
    conn.execute(
        "INSERT INTO memory_archive (memory_id, body, archived_at) VALUES (?, ?, ?)",
        (row_id, cell(row, "body", 0), archived_at),
    )
    conn.execute("UPDATE memory_facts SET archived = 1 WHERE memory_id = ?", (row_id,))
    conn.execute("UPDATE organizational_memory SET trust = 'superseded' WHERE id = ?", (row_id,))


def count_memory(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM organizational_memory").fetchone()[0]


def archived_body(conn, row_id: str) -> str:
    row = conn.execute("SELECT body FROM memory_archive WHERE memory_id = ?", (row_id,)).fetchone()
    if row is None:
        raise LookupError(row_id)
    return cell(row, "body", 0)


def unused(conn) -> list[str]:
    rows = conn.execute(
        "SELECT organizational_memory.id FROM organizational_memory"
        " JOIN memory_facts ON memory_facts.memory_id = organizational_memory.id"
        " WHERE organizational_memory.uses = 0 AND memory_facts.archived = 0 AND memory_facts.replaced_by IS NULL"
    ).fetchall()
    return [cell(row, "id", 0) for row in rows]


def search_lessons(conn, words: str) -> list[str]:
    rows = conn.execute(
        "SELECT organizational_memory.id FROM organizational_memory"
        " JOIN memory_facts ON memory_facts.memory_id = organizational_memory.id"
        " WHERE organizational_memory.kind = 'lesson' AND memory_facts.archived = 0"
        " AND instr(organizational_memory.body, ?) > 0",
        (words,),
    ).fetchall()
    return [cell(row, "id", 0) for row in rows]


def queue_recheck(conn, key: str, queued_at: str) -> None:
    conn.execute(
        "INSERT INTO fact_rechecks (key, queued_at) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET queued_at = excluded.queued_at",
        (key, queued_at),
    )


def recheck_queued(conn, key: str) -> bool:
    return conn.execute("SELECT 1 FROM fact_rechecks WHERE key = ?", (key,)).fetchone() is not None
