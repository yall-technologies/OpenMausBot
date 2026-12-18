"""A missing key on a near task opens work today."""

from orchestrator.db.promise_io import insert_miss
from orchestrator.db.tx import transaction

REASONS = ("access", "upstream", "capacity", "owner", "spare")


class PromiseError(ValueError):
    """A miss needs a reason from the list and a root cause."""


def make_ready(task: dict) -> dict:
    if task.get("days_out", 99) <= 14 and task.get("missing_key"):
        return {"open_today": True, "signal": "missing key"}
    return {"open_today": False, "signal": ""}


def record_miss(conn, council: str, week: str, reason: str, root_cause: str) -> dict:
    if reason not in REASONS or not root_cause.strip():
        raise PromiseError("reason")
    with transaction(conn):
        row_id = insert_miss(conn, council, week, reason, root_cause)
    return {"id": row_id, "reason": reason, "root_cause": root_cause}
