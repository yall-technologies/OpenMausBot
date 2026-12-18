"""Sync rows in the journal, copied tables, and the report views.

The PRD (C2) folds sync_outbox into the local journal: a row to copy is a
journal row of kind sync_row whose stream is the table name."""

import json
import sqlite3
from datetime import datetime, timezone

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def enqueue(conn: sqlite3.Connection, table: str, row_id: str, version: int, payload: dict) -> None:
    conn.execute(
        "INSERT INTO copied_rows (table_name, row_id, row_version, payload_json) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(table_name, row_id) DO UPDATE SET row_version = excluded.row_version, payload_json = excluded.payload_json "
        "WHERE excluded.row_version > copied_rows.row_version",
        (table, row_id, version, json.dumps(payload)),
    )
    body = json.dumps({"row_id": row_id, "row_version": version, "payload_json": json.dumps(payload)})
    conn.execute(
        "INSERT INTO journal (id, stream, stream_seq, kind, payload, occurred_at) "
        "SELECT ?, ?, COALESCE(MAX(stream_seq), 0) + 1, 'sync_row', ?, ? FROM journal WHERE stream = ?",
        (new_id(), table, body, _now(), table),
    )


def pending(conn: sqlite3.Connection) -> list[dict]:
    found = rows(conn, "SELECT rowid AS seq, stream, payload FROM journal WHERE kind = 'sync_row' AND sent_at IS NULL ORDER BY rowid")
    out = []
    for row in found:
        body = json.loads(row["payload"])
        out.append({"seq": row["seq"], "table_name": row["stream"], "row_id": body["row_id"],
                    "row_version": body["row_version"], "payload_json": body["payload_json"]})
    return out


def mark_sent(conn: sqlite3.Connection, seq: int) -> None:
    conn.execute("UPDATE journal SET sent_at = ? WHERE rowid = ? AND kind = 'sync_row'", (_now(), seq))


def replay_from_start(conn: sqlite3.Connection, table: str) -> int:
    updated = conn.execute("UPDATE journal SET sent_at = NULL WHERE kind = 'sync_row' AND stream = ?", (table,))
    return updated.rowcount


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def apply_batch(conn: sqlite3.Connection, batch: list[dict]) -> int:
    changed = 0
    for row in batch:
        current = rows(
            conn,
            "SELECT row_version FROM cloud_rows WHERE table_name = ? AND row_id = ?",
            (row["table_name"], row["row_id"]),
        )
        if current and int(current[0]["row_version"]) >= int(row["row_version"]):
            continue
        conn.execute(
            "INSERT INTO cloud_rows (table_name, row_id, row_version, payload_json) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(table_name, row_id) DO UPDATE SET row_version = excluded.row_version, payload_json = excluded.payload_json",
            (row["table_name"], row["row_id"], row["row_version"], row["payload_json"]),
        )
        changed += 1
    return changed


def copied(conn: sqlite3.Connection, table: str, row_id: str) -> dict | None:
    found = rows(conn, "SELECT * FROM copied_rows WHERE table_name = ? AND row_id = ?", (table, row_id))
    return found[0] if found else None


def save_digest(conn: sqlite3.Connection, table: str, local_digest: str, cloud_digest: str) -> None:
    conn.execute(
        "INSERT INTO table_digests (table_name, local_digest, cloud_digest) VALUES (?, ?, ?) "
        "ON CONFLICT(table_name) DO UPDATE SET local_digest = excluded.local_digest, cloud_digest = excluded.cloud_digest",
        (table, local_digest, cloud_digest),
    )


def digests(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM table_digests ORDER BY table_name")


def save_day(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO report_days (day, heard, started, shipped, parked, gear2, questions, open_defaults, guessed, marked_wrong, messages) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["day"], row["heard"], row["started"], row["shipped"], row["parked"], row["gear2"],
            row["questions"], row["open_defaults"], row["guessed"], row["marked_wrong"], row["messages"],
        ),
    )


def line15(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM v_line15 ORDER BY day")


def coverage(conn: sqlite3.Connection) -> int:
    return int(rows(conn, "SELECT covered FROM v_split_coverage")[0]["covered"])


def reading(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT kind, right_count FROM v_reading_right ORDER BY kind")


def save_split(conn: sqlite3.Connection, message_id: str, sentences: int, landed: int) -> None:
    conn.execute(
        "INSERT INTO split_messages (message_id, sentences, landed) VALUES (?, ?, ?)",
        (message_id, sentences, landed),
    )


def save_reading(conn: sqlite3.Connection, row_id: str, kind: str, marked_wrong: int) -> None:
    conn.execute(
        "INSERT INTO reading_results (id, kind, marked_wrong) VALUES (?, ?, ?)",
        (row_id, kind, marked_wrong),
    )


def save_chatter(conn: sqlite3.Connection, row_id: str, has_result: int) -> None:
    conn.execute("INSERT INTO chatter (id, has_result) VALUES (?, ?)", (row_id, has_result))


def chatter_count(conn: sqlite3.Connection) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM chatter WHERE has_result = 0")
    return int(found[0]["n"])
