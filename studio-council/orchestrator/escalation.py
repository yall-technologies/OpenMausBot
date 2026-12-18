"""Escalation caps enforced by the escalations table."""

import sqlite3

from orchestrator.db.escalation_io import insert_escalation, must_go_to_owner, notify_owner_once
from orchestrator.plan_b import cannot_build_allowed


class EscalationError(ValueError):
    """This verdict is not allowed yet."""


class Council:
    """The council port. A cap decision must not call review."""

    def review(self, evidence: dict) -> str:
        raise RuntimeError("council model is not configured")


def decide(
    conn: sqlite3.Connection,
    workspace: str,
    milestone: str,
    verdict: str,
    playbook: dict | None,
    council: Council | None = None,
    failed_plans: int = 0,
    stop_right: bool = False,
    created_at: str = "2026-12-18T00:00:00Z",
) -> dict:
    council = council or Council()
    if must_go_to_owner(conn, workspace, milestone):
        insert_escalation(conn, workspace, milestone, "cannot_build", created_at)
        sent = notify_owner_once(
            conn,
            workspace,
            milestone,
            "cannot build: the escalation cap is spent",
            created_at,
        )
        return {"verdict": "cannot_build", "model_calls": 0, "owner_messages": sent, "closed": True}
    if verdict == "cannot_build" and not cannot_build_allowed(failed_plans, stop_right):
        raise EscalationError("cannot_build after one failed plan is refused")
    if verdict in ("continue", "change_course") and not playbook:
        raise EscalationError("playbook row required")
    council.review({"workspace": workspace, "milestone": milestone, "verdict": verdict})
    insert_escalation(conn, workspace, milestone, verdict, created_at)
    return {"verdict": verdict, "model_calls": 1, "owner_messages": 0, "closed": bool(playbook)}
