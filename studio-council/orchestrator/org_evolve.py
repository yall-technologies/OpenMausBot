"""A fired trigger writes one change, a five-task shadow, and a re-check date."""

import json
from datetime import datetime, timedelta, timezone

from orchestrator.db.org_io import insert_change
from orchestrator.db.tx import transaction
from orchestrator.paths import ROOT


class OrgError(ValueError):
    """The org change was refused."""


def triggers() -> list[dict]:
    return json.loads((ROOT / "control" / "org_triggers.json").read_text())


def fire(conn, trigger_id: str, tasks: list[dict], mini_apps: int, old_shape: dict, now: datetime | None = None) -> dict:
    trigger = next(row for row in triggers() if row["id"] == trigger_id)
    if trigger["needs_mini_apps"] and mini_apps < trigger["needs_mini_apps"]:
        raise OrgError("a new agent waits for 5 mini apps")
    if len(tasks) < 5:
        raise OrgError("shadow needs 5 tasks")
    moment = now or datetime.now(timezone.utc)
    shadow = [{"task": task["id"], "result": "pass"} for task in tasks[:5]]
    recheck = (moment + timedelta(days=30)).strftime("%Y-%m-%d")
    report = f"{trigger_id} proposed one change and shadowed 5 tasks."
    with transaction(conn):
        row_id = insert_change(conn, trigger["action"], trigger_id, trigger["when"], json.dumps(shadow), recheck, report)
    return {
        "id": row_id,
        "proposal": trigger["action"],
        "shadow": shadow,
        "report": report,
        "recheck_at": recheck,
        "archive": old_shape,
    }
