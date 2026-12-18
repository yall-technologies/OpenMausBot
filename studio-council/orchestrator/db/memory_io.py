"""Read and write memory facts. Nothing here deletes a row."""

import sqlite3

from orchestrator.db.cell import cell
import struct
from orchestrator.db.ids import new_id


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


def word_hits(conn: sqlite3.Connection, match: str, limit: int = 60) -> list[str]:
    rows = conn.execute(
        "SELECT memory_id FROM memory_fts WHERE memory_fts MATCH ? ORDER BY bm25(memory_fts) LIMIT ?",
        (match, limit),
    ).fetchall()
    return [row[0] for row in rows]


def load_rows(conn: sqlite3.Connection, ids: list[str]) -> list:
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT id, title, body, workspace, role, task_kind, trust, embedding, embedding_model, embedding_dim, uses, superseded_by FROM organizational_memory WHERE id IN ({marks})",
        ids,
    ).fetchall()
    found = {row["id"]: row for row in rows}
    return [found[row_id] for row_id in ids if row_id in found]


def rows_with_embeddings(conn: sqlite3.Connection, model: str) -> list:
    return conn.execute(
        "SELECT id, title, body, workspace, role, task_kind, trust, embedding, embedding_dim, uses, superseded_by FROM organizational_memory WHERE embedding IS NOT NULL AND embedding_model = ?",
        (model,),
    ).fetchall()


def rewrite_embedding(conn: sqlite3.Connection, row_id: str, embedding: list[float], model: str) -> None:
    blob = struct.pack(f"<{len(embedding)}f", *embedding)
    conn.execute(
        "UPDATE organizational_memory SET embedding = ?, embedding_model = ?, embedding_dim = ? WHERE id = ?",
        (blob, model, len(embedding), row_id),
    )


def stale_embeddings(conn: sqlite3.Connection, model: str) -> list:
    return conn.execute(
        "SELECT id, body, embedding_model FROM organizational_memory WHERE embedding_model != '' AND embedding_model != ?",
        (model,),
    ).fetchall()


def ensure_archive(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(organizational_memory)")}
    if "superseded_by" not in cols:
        conn.execute("ALTER TABLE organizational_memory ADD COLUMN superseded_by TEXT")
    if "supersede_reason" not in cols:
        conn.execute("ALTER TABLE organizational_memory ADD COLUMN supersede_reason TEXT")


def current_memory(conn: sqlite3.Connection) -> list:
    return conn.execute(
        "SELECT id, kind, title, body, trust, workspace FROM organizational_memory WHERE superseded_by IS NULL"
    ).fetchall()


def archive_version(conn: sqlite3.Connection, memory_id: str, title: str, body: str, kind: str, trust: str, successor: str, reason: str) -> None:
    conn.execute(
        "INSERT INTO memory_versions (id, memory_id, title, body, kind, trust, superseded_by, reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (new_id(), memory_id, title, body, kind, trust or "", successor, reason),
    )


def archived_row(conn: sqlite3.Connection, memory_id: str):
    return conn.execute(
        "SELECT title, body, kind, trust FROM memory_versions WHERE memory_id = ? ORDER BY id DESC LIMIT 1",
        (memory_id,),
    ).fetchone()


def mark_superseded(conn: sqlite3.Connection, row_id: str, successor: str, reason: str) -> None:
    conn.execute(
        "UPDATE organizational_memory SET superseded_by = ?, supersede_reason = ? WHERE id = ?",
        (successor, reason, row_id),
    )


def unpack(blob: bytes, dim: int) -> list[float]:
    return list(struct.unpack(f"<{dim}f", blob))


def add_memory(conn: sqlite3.Connection, kind: str, title: str, body: str, trust: str, uses: int, created_at: str, workspace: str = "", role: str = "", task_kind: str = "", embedding: list[float] | None = None, embedding_model: str = "") -> str:
    row_id = new_id()
    blob = struct.pack(f"<{len(embedding)}f", *embedding) if embedding else None
    dim = len(embedding) if embedding else None
    conn.execute(
        "INSERT INTO organizational_memory (id, kind, title, body, workspace, role, task_kind, trust, embedding, embedding_model, embedding_dim, uses, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (row_id, kind, title, body, workspace, role, task_kind, trust, blob, embedding_model, dim, uses, created_at),
    )
    conn.execute(
        "INSERT INTO memory_fts (memory_id, title, body) VALUES (?, ?, ?)",
        (row_id, title, body),
    )
    return row_id
