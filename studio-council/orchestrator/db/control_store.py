"""Workspace, milestone, deadline, and control-row access."""

from orchestrator.db.inbox_store import InboxError
from orchestrator.db.unit import rows


class ControlStore:
    def __init__(self, unit):
        self.conn = unit.conn

    def workspaces(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM workspaces ORDER BY slug")

    def workspace(self, slug: str) -> dict | None:
        found = rows(self.conn, "SELECT * FROM workspaces WHERE slug = ?", (slug,))
        return found[0] if found else None

    def events(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM events ORDER BY created_at")

    def milestones(self, workspace: str) -> list[dict]:
        return rows(self.conn, "SELECT * FROM milestones WHERE workspace = ? ORDER BY seq", (workspace,))

    def status(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM v_status ORDER BY workspace")

    def gate_runs(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM gate_runs ORDER BY created_at")

    def escalations(self) -> list[dict]:
        return rows(self.conn, "SELECT * FROM escalations ORDER BY created_at")

    def control(self, key: str) -> str | None:
        found = rows(self.conn, "SELECT value FROM system_controls WHERE key = ?", (key,))
        return found[0]["value"] if found else None

    def set_control(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO system_controls (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    def set_deadline(self, slug: str, deadline: str) -> None:
        updated = self.conn.execute(
            "UPDATE workspaces SET deadline = ?, forecast_date = ? WHERE slug = ?",
            (deadline, deadline, slug),
        )
        if updated.rowcount != 1:
            raise InboxError(404, "no workspace for that deadline")

    def add_event(self, row_id: str, workspace: str | None, kind: str, created_at: str, milestone: str | None = None) -> None:
        self.conn.execute(
            "INSERT INTO events (id, workspace, milestone, kind, attempt, step_seq, state, created_at) VALUES (?, ?, ?, ?, 0, 0, 'done', ?)",
            (row_id, workspace, milestone, kind, created_at),
        )

    def add_milestone(self, row_id: str, workspace: str, seq: int, title: str) -> None:
        self.conn.execute(
            "INSERT INTO milestones (id, workspace, seq, title) VALUES (?, ?, ?, ?)",
            (row_id, workspace, seq, title),
        )

    def set_state(self, slug: str, state: str) -> None:
        updated = self.conn.execute("UPDATE workspaces SET state = ? WHERE slug = ?", (state, slug))
        if updated.rowcount != 1:
            raise InboxError(404, "no such workspace")

    def pause_workspace(self, slug: str) -> None:
        updated = self.conn.execute("UPDATE workspaces SET paused = 1 WHERE slug = ?", (slug,))
        if updated.rowcount != 1:
            raise InboxError(404, "no such workspace")

    def escalate(self, row_id: str, workspace: str | None, reason: str, created_at: str) -> None:
        self.conn.execute(
            "INSERT INTO escalations (id, workspace, reason, created_at) VALUES (?, ?, ?, ?)",
            (row_id, workspace, reason, created_at),
        )

    def remember_branch(self, branch: str, keep_until: str) -> None:
        self.conn.execute(
            "INSERT INTO branch_keeps (branch, keep_until) VALUES (?, ?) ON CONFLICT(branch) DO UPDATE SET keep_until = excluded.keep_until",
            (branch, keep_until),
        )

    def branch(self, branch: str) -> dict | None:
        found = rows(self.conn, "SELECT * FROM branch_keeps WHERE branch = ?", (branch,))
        return found[0] if found else None

    def add_gate_run(self, row_id: str, milestone: str, command: str, exit_code: int, output_path: str, created_at: str) -> None:
        self.conn.execute(
            "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at) VALUES (?, ?, 0, ?, ?, ?, ?)",
            (row_id, milestone, command, exit_code, output_path, created_at),
        )

    def load_terms(self, terms: dict[str, str]) -> None:
        for heard, mapped in terms.items():
            self.conn.execute(
                "INSERT INTO owner_terms (heard, means) VALUES (?, ?) ON CONFLICT(heard) DO UPDATE SET means = excluded.means",
                (heard, mapped),
            )

    def terms(self) -> dict[str, str]:
        return {row["heard"]: row["means"] for row in rows(self.conn, "SELECT heard, means FROM owner_terms")}
