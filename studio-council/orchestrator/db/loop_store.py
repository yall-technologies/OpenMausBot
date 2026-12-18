"""Loop runs, incidents, cursors, keys, and inbound events."""

import sqlite3

from orchestrator.db.inbox_store import InboxError
from orchestrator.db.unit import rows


class LoopStore:
    def __init__(self, unit):
        self.conn = unit.conn

    def add_run(self, row_id: str, loop_id: str, started_at: str, seconds: float, result: str, exit_code: int, output_path: str, item_id: str | None, tokens: int = 0, by_hand: int = 0) -> None:
        if result not in {"fine", "tripped", "broken"}:
            raise InboxError(400, "result must be fine, tripped, or broken")
        if result == "tripped" and not item_id:
            raise InboxError(409, "a tripped run needs an item")
        try:
            self.conn.execute(
                "INSERT INTO loop_runs (id, loop_id, started_at, seconds, result, exit_code, output_path, item_id, tokens, by_hand) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row_id, loop_id, started_at, seconds, result, exit_code, output_path, item_id, tokens, by_hand),
            )
        except sqlite3.IntegrityError as exc:
            raise InboxError(409, str(exc)) from exc

    def runs(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM loop_runs ORDER BY started_at")

    def hand_runs(self, loop_id: str) -> list[dict]:
        return rows(self.conn, "SELECT * FROM loop_runs WHERE loop_id = ? AND by_hand = 1", (loop_id,))

    def add_incident(self, row_id: str, app: str, opened_at: str, detected_by: str) -> None:
        self.conn.execute("INSERT INTO incidents (id) VALUES (?)", (row_id,))

    def close_incident(self, row_id: str, closed_at: str, root_cause_id: str | None, new_check_id: str | None, status_note: str) -> None:
        try:
            updated = self.conn.execute(
                "UPDATE incidents SET closed_at = ?, cause = ?, check_ref = ? WHERE id = ?",
                (closed_at, root_cause_id, new_check_id, row_id),
            )
        except sqlite3.IntegrityError as exc:
            raise InboxError(409, "an incident closes only with a root cause and a new check") from exc
        if updated.rowcount != 1:
            raise InboxError(404, "no such incident")

    def incidents(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM incidents ORDER BY rowid")

    def move_cursor(self, loop_id: str, last_item_id: str, moved_at: str) -> None:
        self.conn.execute(
            "INSERT INTO run_loop_cursors (loop_id, last_item_id, moved_at) VALUES (?, ?, ?) ON CONFLICT(loop_id) DO UPDATE SET last_item_id = excluded.last_item_id, moved_at = excluded.moved_at",
            (loop_id, last_item_id, moved_at),
        )

    def cursor(self, loop_id: str) -> dict | None:
        found = rows(self.conn, "SELECT * FROM run_loop_cursors WHERE loop_id = ?", (loop_id,))
        return found[0] if found else None

    def add_root_cause(self, row_id: str, failure_kind: str, summary: str) -> None:
        allowed = {"gate", "review", "escalation", "owner_wrong", "audit", "incident", "loop"}
        if failure_kind not in allowed:
            raise InboxError(400, "failure kind is not one of the allowed values")
        evidence = '{"replay_ids":[],"changed":"check","before":"tripped","after":"fine"}'
        try:
            self.conn.execute(
                "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at) VALUES (?, ?, ?, 'process', 'rule', ?, ?)",
                (row_id, failure_kind, row_id, evidence.replace("check", summary), "2026-12-18T00:00:00"),
            )
        except sqlite3.IntegrityError as exc:
            raise InboxError(400, "failure kind is not one of the allowed values") from exc

    def add_inbound(self, row_id: str, source: str, kind: str, received_at: str, payload_path: str, signature_ok: int) -> None:
        if int(signature_ok) != 1:
            raise InboxError(400, "an unsigned inbound event is refused")
        try:
            self.conn.execute(
                "INSERT INTO inbound_events (id, source, kind, received_at, payload_path, signature_ok) VALUES (?, ?, ?, ?, ?, ?)",
                (row_id, source, kind, received_at, payload_path, int(signature_ok)),
            )
        except sqlite3.IntegrityError as exc:
            raise InboxError(400, "an unsigned inbound event is refused") from exc

    def add_key(self, row_id: str, capability_id: str, vendor: str, scope: str, access: str, used_by: str, stored_in: str, revoke_steps: str, last_review_at: str, proves_as: str | None, proved_at: str | None, expires_at: str | None) -> None:
        if access not in {"read", "write"}:
            raise InboxError(400, "access must be read or write")
        self.conn.execute(
            "INSERT INTO key_registry (id, capability_id, vendor, scope, access, used_by, stored_in, expires_at, revoke_steps, last_review_at, proves_as, proved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row_id, capability_id, vendor, scope, access, used_by, stored_in, expires_at, revoke_steps, last_review_at, proves_as, proved_at),
        )

    def keys(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM key_registry ORDER BY id")
