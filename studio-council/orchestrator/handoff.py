"""A session does not close without a handoff. A promise becomes a row."""

from datetime import datetime, timedelta, timezone

from orchestrator.db.handoff_io import handoff_for, insert_commitment, insert_handoff, raise_overdue
from orchestrator.db.tx import transaction

PROMISES = ("i'll send", "i'll add", "next i will", "sending you")


class HandoffError(ValueError):
    """The session has no handoff row."""


def close_session(conn, session_id: str, handoff: dict | None, *, auto: bool = False) -> dict:
    with transaction(conn):
        existing = handoff_for(conn, session_id)
        if existing is None:
            if not auto or handoff is None:
                raise HandoffError("a session cannot close without a handoff row")
            insert_handoff(
                conn, session_id, handoff["finished"], handoff["proof_ids"],
                handoff["open_items"], handoff["next_action"], handoff["owner_bot"], 1,
            )
        elif handoff is not None:
            insert_handoff(
                conn, session_id, handoff["finished"], handoff["proof_ids"],
                handoff["open_items"], handoff["next_action"], handoff["owner_bot"], 0,
            )
    return {"closed": True, "auto": auto and existing is None}


def context_pack(conn, session_id: str) -> dict:
    row = handoff_for(conn, session_id)
    if row is None:
        raise HandoffError("no handoff")
    return {"first": {"owner": row["owner_bot"], "next": row["next_action"]}}


def catch_promise(conn, text: str, who: str, now: datetime | None = None) -> dict | None:
    lowered = text.lower()
    if not any(phrase in lowered for phrase in PROMISES):
        return None
    moment = now or datetime.now(timezone.utc)
    due = (moment + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with transaction(conn):
        row_id = insert_commitment(conn, text, who, due)
    return {"id": row_id, "due_at": due}


def watchdog(conn, now: str) -> dict:
    with transaction(conn):
        raised = raise_overdue(conn, now)
    return {"overdue": len(raised), "rows": raised}
