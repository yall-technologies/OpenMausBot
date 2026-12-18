"""Catch a broken preview journey before the inspector, and open an incident for a short outage."""

from datetime import datetime

from orchestrator.db.ids import new_id


def catch_journey(journeys: list[dict]) -> dict:
    caught = []
    for journey in journeys:
        if any(not step.get("ok", True) for step in journey["steps"]):
            caught.append(journey["name"])
    return {"caught": caught, "inspector_called": False}


def staged_outage(studio, down_at: datetime, now: datetime) -> str | None:
    delta = (now - down_at).total_seconds()
    if delta < 0 or delta > 300:
        return None
    row_id = new_id()
    with studio.unit.transaction():
        studio.loops.add_incident(row_id, "preview", now.isoformat(timespec="seconds"), "outage")
    return row_id
