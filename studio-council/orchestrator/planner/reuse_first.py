"""Attach an existing table before a task is allowed to proceed."""

from orchestrator.db.reuse_io import insert_reuse, table_names
from orchestrator.db.tx import transaction


class ReuseError(ValueError):
    """The reuse question is still open."""


def reuse_first(conn, task: dict) -> dict:
    title = str(task.get("title") or "")
    task_id = str(task.get("id") or "")
    milestone = str(task.get("milestone") or "")
    if not task_id or not milestone:
        raise ReuseError("task id and milestone are required")
    attached = ""
    if "notification" in title.lower():
        attached = next((name for name in table_names(conn) if "notification" in name.lower()), "")
        if not attached:
            raise ReuseError("notifications has no existing table")
    answer = str(task.get("answer") or "").strip()
    if not answer:
        raise ReuseError("rejected until the reuse question is answered")
    with transaction(conn):
        insert_reuse(conn, task_id, milestone, attached or "none", answer)
    return {"task_id": task_id, "table": attached}
