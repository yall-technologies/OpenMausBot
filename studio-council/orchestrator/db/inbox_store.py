"""Inbox writes. Check-off is the only path that sets status to done."""

import json
import sqlite3

from orchestrator.db.unit import rows


class InboxError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class InboxStore:
    def __init__(self, unit):
        self.unit = unit
        self.conn = unit.conn

    def capture(self, message_id: str, thread_id: str, author: str, body: str, source: str, captured_at: str, panic_target: str | None) -> bool:
        if source not in {"thread", "room", "proxy"}:
            raise InboxError(400, "source must be thread, room, or proxy")
        if not body.strip():
            raise InboxError(400, "message body is empty")
        if not author.strip() or not thread_id.strip():
            raise InboxError(400, "author and thread are required")
        if rows(self.conn, "SELECT message_id FROM inbox_raw WHERE message_id = ?", (message_id,)):
            return False
        with self.unit.transaction():
            self.conn.execute(
                "INSERT INTO inbox_raw (message_id, thread_id, author, body, source, captured_at, panic_target) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (message_id, thread_id, author, body, source, captured_at, panic_target),
            )
        return True

    def file_item(self, item_id: str, kind: str, text: str, workspace: str | None, sources: list[str], signature: str | None = None, loop_id: str | None = None) -> None:
        if not text.strip():
            raise InboxError(400, "empty item")
        if not sources:
            raise InboxError(400, "an item needs a source message")
        self.conn.execute(
            "INSERT INTO inbox_items (id, kind, text, workspace, status, source_message_ids, signature, loop_id, trip_count) VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, 1)",
            (item_id, kind, text.strip(), workspace, json.dumps(sources), signature, loop_id),
        )

    def merge_sources(self, item_id: str, sources: list[str]) -> None:
        self.conn.execute(
            "UPDATE inbox_items SET source_message_ids = ? WHERE id = ?",
            (json.dumps(sources), item_id),
        )

    def complete(self, item_id: str, proof_ref: str, proof_by: str, worker: str) -> None:
        if not proof_ref or not proof_by:
            raise InboxError(400, "proof ref and proof author are required")
        if proof_by == worker:
            raise InboxError(409, "proof author is the worker")
        item = self.one("SELECT * FROM inbox_items WHERE id = ?", (item_id,))
        if item is None:
            raise InboxError(404, "no such item")
        if item["status"] == "done":
            raise InboxError(409, "item is already done")
        with self.unit.transaction():
            self.conn.execute(
                "INSERT INTO checkoff_grants (item_id, proof_ref, proof_by) VALUES (?, ?, ?)",
                (item_id, proof_ref, proof_by),
            )
            updated = self.conn.execute(
                "UPDATE inbox_items SET status = 'done', proof_kind = 'proof', proof_ref = ?, proof_by = ?, worker = ? WHERE id = ?",
                (proof_ref, proof_by, worker, item_id),
            )
            if updated.rowcount != 1:
                raise InboxError(409, "check-off did not apply")

    def ask(self, row_id: str, thread_id: str, question: str, top_slug: str, piece_text: str, piece_kind: str, source_message_id: str, asked_at: str, due_at: str) -> None:
        self.conn.execute(
            "INSERT INTO asks (id, thread_id, question, top_slug, piece_text, piece_kind, source_message_id, asked_at, due_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row_id, thread_id, question, top_slug, piece_text, piece_kind, source_message_id, asked_at, due_at),
        )

    def answer_ask(self, row_id: str, answer: str, answered_at: str) -> None:
        self.conn.execute("UPDATE asks SET answer = ?, answered_at = ? WHERE id = ?", (answer, answered_at, row_id))

    def receipt(self, row_id: str, message_id: str, seconds: float, text: str, minutes_to_started: float | None = None, recorded_at: str = "") -> None:
        self.conn.execute(
            "INSERT INTO intake_receipts (id, message_id, seconds_to_receipt, minutes_to_started, receipt_text, model_called) VALUES (?, ?, ?, ?, ?, 0)",
            (row_id, message_id, seconds, minutes_to_started, text),
        )
        pack_id = row_id + ":pack"
        self.conn.execute(
            "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens) VALUES (?, ?, 'andy', ?, '[]', 1)",
            (pack_id, message_id, recorded_at),
        )
        self.conn.execute(
            "INSERT INTO grounding_log (id, pack_id, replied_at, result, seconds_to_receipt, minutes_to_started, receipt_text, model_called, message_id) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)",
            (row_id + ":ground", pack_id, recorded_at, text, seconds, minutes_to_started, text, message_id),
        )

    def mark_started(self, message_id: str, minutes: float) -> None:
        updated = self.conn.execute(
            "UPDATE intake_receipts SET minutes_to_started = ? WHERE message_id = ?",
            (minutes, message_id),
        )
        self.conn.execute(
            "UPDATE grounding_log SET minutes_to_started = ? WHERE message_id = ?",
            (minutes, message_id),
        )
        if updated.rowcount != 1:
            raise InboxError(404, "no receipt for that message")

    def post(self, row_id: str, to_whom: str, body: str, kind: str, created_at: str, thread_id: str | None) -> None:
        if to_whom not in {"owner", "andy", "council"}:
            raise InboxError(400, "unknown recipient")
        self.conn.execute(
            "INSERT INTO andy_out (id, to_whom, body, kind, created_at, thread_id) VALUES (?, ?, ?, ?, ?, ?)",
            (row_id, to_whom, body, kind, created_at, thread_id),
        )

    def one(self, sql: str, args: tuple = ()) -> dict | None:
        found = rows(self.conn, sql, args)
        return found[0] if found else None

    def items(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM inbox_items ORDER BY rowid")

    def open_items(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM inbox_items WHERE status = 'pending' ORDER BY rowid")

    def raw_all(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM inbox_raw ORDER BY captured_at")

    def ledger(self, message_id: str) -> list[dict]:
        return rows(self.conn, "SELECT * FROM owner_ledger WHERE source_message = ?", (message_id,))

    def outs(self, to_whom: str | None = None) -> list[dict]:
        if to_whom is None:
            return rows(self.conn, "SELECT * FROM andy_out ORDER BY created_at")
        return rows(self.conn, "SELECT * FROM andy_out WHERE to_whom = ? ORDER BY created_at", (to_whom,))

    def open_asks(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM asks WHERE answered_at IS NULL ORDER BY asked_at")

    def receipts(self, message_id: str) -> list[dict]:
        return rows(self.conn, "SELECT * FROM intake_receipts WHERE message_id = ?", (message_id,))

    def grounding(self, message_id: str) -> list[dict]:
        return rows(self.conn, "SELECT * FROM grounding_log WHERE message_id = ?", (message_id,))

    def loop_item(self, loop_id: str, signature: str) -> dict | None:
        return self.one(
            "SELECT * FROM inbox_items WHERE loop_id = ? AND signature = ? AND status = 'pending'",
            (loop_id, signature),
        )

    def bump_trip(self, item_id: str) -> None:
        self.conn.execute("UPDATE inbox_items SET trip_count = trip_count + 1 WHERE id = ?", (item_id,))
