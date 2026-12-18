"""Read and write the idea index, its lookups, and a plug-back."""

import json
import sqlite3

from orchestrator.db.cell import cell
from orchestrator.db.ids import new_id


def replace_all(conn: sqlite3.Connection, rows: list[dict]) -> None:
    conn.execute("DELETE FROM idea_index")
    conn.execute("DELETE FROM idea_meta")
    for row in rows:
        conn.execute(
            "INSERT INTO idea_meta (ref, shelf, title, body, tags, first_said_at, state, replug, source_file, why, file, step, link)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                row["ref"], row["shelf"], row["title"], row["body"], row["tags"], row.get("first_said_at"),
                row["state"], row["replug"], row["source_file"], row["why"], row["file"], row["step"], row["link"],
            ),
        )
        conn.execute(
            "INSERT INTO idea_index (shelf, ref, title, body, tags, first_said_at, state, replug) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                row["shelf"], row["ref"], row["title"], row["body"], row["tags"],
                row.get("first_said_at"), row["state"], row["replug"],
            ),
        )


def search(conn: sqlite3.Connection, match: str) -> list[str]:
    rows = conn.execute(
        "SELECT ref FROM idea_index WHERE idea_index MATCH ?",
        (match,),
    ).fetchall()
    return [cell(row, "ref", 0) for row in rows]


def refs(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT ref FROM idea_meta ORDER BY ref").fetchall()
    return [cell(row, "ref", 0) for row in rows]


_META = (
    "ref", "shelf", "title", "body", "tags", "first_said_at", "state", "replug",
    "source_file", "why", "file", "step", "link",
)


def _meta(row) -> dict:
    if hasattr(row, "keys"):
        return {key: row[key] for key in _META}
    return dict(zip(_META, row))


def get_meta(conn: sqlite3.Connection, ref: str) -> dict | None:
    row = conn.execute(
        "SELECT ref, shelf, title, body, tags, first_said_at, state, replug, source_file, why, file, step, link"
        " FROM idea_meta WHERE ref = ?",
        (ref,),
    ).fetchone()
    if row is None:
        return None
    return _meta(row)


def rows_where(conn: sqlite3.Connection, shelf: str) -> list[dict]:
    found = conn.execute(
        "SELECT ref, shelf, title, body, tags, first_said_at, state, replug, source_file, why, file, step, link"
        " FROM idea_meta WHERE shelf = ? ORDER BY ref",
        (shelf,),
    ).fetchall()
    return [_meta(row) for row in found]


def set_state(conn: sqlite3.Connection, ref: str, state: str) -> None:
    updated = conn.execute("UPDATE idea_meta SET state = ? WHERE ref = ?", (state, ref))
    if updated.rowcount != 1:
        raise LookupError(ref)
    conn.execute("UPDATE idea_index SET state = ? WHERE ref = ?", (state, ref))


def count_meta(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM idea_meta").fetchone()[0]


def insert_lookup(conn: sqlite3.Connection, asked_at: str, message_id: str | None, query: str, hits: list, kind: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO idea_lookups (id, asked_at, message_id, query, hits_json, answer_kind) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, asked_at, message_id, query, json.dumps(hits), kind),
    )
    return row_id


def mark_miss(conn: sqlite3.Connection, lookup_id: str) -> None:
    updated = conn.execute("UPDATE idea_lookups SET was_miss = 1 WHERE id = ? AND answer_kind = 'new'", (lookup_id,))
    if updated.rowcount != 1:
        raise LookupError(lookup_id)


def insert_parked(conn: sqlite3.Connection, idea_id: str, action: str, at: str, detail: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO parked_log (id, idea_id, action, at, detail) VALUES (?, ?, ?, ?, ?)",
        (row_id, idea_id, action, at, detail),
    )
    return row_id


def parked_for(conn: sqlite3.Connection, idea_id: str) -> list[str]:
    rows = conn.execute(
        "SELECT action FROM parked_log WHERE idea_id = ? ORDER BY at",
        (idea_id,),
    ).fetchall()
    return [cell(row, "action", 0) for row in rows]


def insert_work(conn: sqlite3.Connection, idea_id: str, phase: str, title: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO idea_work (id, idea_id, phase, title, state) VALUES (?, ?, ?, ?, 'open')",
        (row_id, idea_id, phase, title),
    )
    return row_id


def work_for(conn: sqlite3.Connection, idea_id: str) -> dict | None:
    row = conn.execute("SELECT id, phase, title, state FROM idea_work WHERE idea_id = ?", (idea_id,)).fetchone()
    if row is None:
        return None
    return {"id": cell(row, "id", 0), "phase": cell(row, "phase", 1), "title": cell(row, "title", 2), "state": cell(row, "state", 3)}


def weekly(conn: sqlite3.Connection) -> dict:
    def count(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

    shelves = {}
    for row in conn.execute("SELECT answer_kind, COUNT(*) AS n FROM idea_lookups GROUP BY answer_kind"):
        shelves[cell(row, "answer_kind", 0)] = cell(row, "n", 1)
    return {
        "messages": count("SELECT COUNT(*) FROM idea_lookups"),
        "hits": shelves,
        "misses": count("SELECT COUNT(*) FROM idea_lookups WHERE was_miss = 1"),
        "plugged": count("SELECT COUNT(*) FROM idea_lookups WHERE plugged_back = 1"),
    }


def mark_plugged(conn: sqlite3.Connection, lookup_id: str) -> None:
    conn.execute("UPDATE idea_lookups SET plugged_back = 1 WHERE id = ?", (lookup_id,))
