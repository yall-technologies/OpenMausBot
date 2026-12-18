"""The only SQL that writes organizational_memory."""

import sqlite3
import struct

from orchestrator.db.ids import new_id


def insert_memory(conn: sqlite3.Connection, kind: str, title: str, body: str, trust: str, uses: int, created_at: str, workspace: str = "", role: str = "", task_kind: str = "", embedding: list[float] | None = None, embedding_model: str = "") -> str:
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
