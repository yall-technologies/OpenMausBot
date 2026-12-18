"""If builds have been idle for two hours, hand Andy the pending list. The Owner is not asked."""

from datetime import datetime

from orchestrator.db.ids import new_id

BUILD_KINDS = {"type", "gate", "work_order", "plan"}


def idle_watch(studio, now: str, idle_seconds: int = 7200) -> bool:
    pending = studio.inbox.open_items()
    if not pending:
        return False
    stamps = [row["created_at"] for row in studio.control.events() if row["kind"] in BUILD_KINDS]
    if stamps:
        latest = max(stamps)
        if (datetime.fromisoformat(now) - datetime.fromisoformat(latest)).total_seconds() < idle_seconds:
            return False
    brief = "Planning pending items: " + "; ".join(row["text"].replace("?", "") for row in pending)
    if "?" in brief:
        raise ValueError("owner question")
    before = len(studio.inbox.outs("owner"))
    studio.inbox.post(new_id(), "andy", brief, "planning", now, None)
    if len(studio.inbox.outs("owner")) != before:
        raise RuntimeError("idle watch wrote to the owner")
    return True
