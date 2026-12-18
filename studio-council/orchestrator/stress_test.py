"""A recommendation needs a stress-test record before it is delivered."""

from orchestrator.db.dispatch_io import failed_idea, insert_failed_idea
from orchestrator.db.tx import transaction

FIELDS = ("elite", "edges", "method", "verdict")
METHODS = {"simulation", "scenarios", "premortem"}


class StressError(ValueError):
    """The recommendation was refused."""


def present(conn, idea: str, record: dict | None, touched: list[str]) -> dict:
    if failed_idea(conn, idea):
        raise StressError("repeat")
    if not record:
        raise StressError("refused")
    for key in FIELDS:
        if not record.get(key):
            raise StressError(key)
    mentioned = set(record["edges"])
    left_out = [edge for edge in touched if edge not in mentioned]
    if left_out:
        raise StressError(left_out[0])
    if record.get("changes_number") and record["method"] not in METHODS:
        raise StressError("scenario")
    if record["verdict"] != "pass":
        with transaction(conn):
            insert_failed_idea(conn, idea, str(record.get("reason") or "fail"), "2026-12-18T00:00:00Z")
        return {"delivered": False, "research": True}
    return {"delivered": True, "line": f"Tested against {record['method']}."}
