"""Schedules, deadlines, and the control rows the daemon reads."""

from orchestrator.db.inbox_store import InboxError
from orchestrator.db.unit import rows


class ScheduleStore:
    def __init__(self, unit):
        self.conn = unit.conn

    def add(self, row_id: str, workspace: str | None, what: str, when_iso: str | None, cron: str | None, who: str | None, kind: str, state: str) -> None:
        if not what.strip():
            raise InboxError(400, "a schedule needs words")
        if kind not in {"reminder", "check", "deadline"}:
            raise InboxError(400, "unknown schedule kind")
        if state not in {"armed", "fired", "reported"}:
            raise InboxError(400, "unknown schedule state")
        self.conn.execute(
            "INSERT INTO schedules (id, workspace, what, when_iso, cron, who, state, kind) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (row_id, workspace, what.strip(), when_iso, cron, who, state, kind),
        )

    def mark(self, row_id: str, state: str, reason: str | None = None, when_iso: str | None = None) -> None:
        if when_iso is None:
            updated = self.conn.execute("UPDATE schedules SET state = ?, reason = ? WHERE id = ?", (state, reason, row_id))
        else:
            updated = self.conn.execute(
                "UPDATE schedules SET state = ?, reason = ?, when_iso = ? WHERE id = ?",
                (state, reason, when_iso, row_id),
            )
        if updated.rowcount != 1:
            raise InboxError(404, "no such schedule")

    def all(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM schedules ORDER BY rowid")

