"""Queue a task when its last blocker finishes, and respect lanes."""

from collections import Counter


class DispatchError(ValueError):
    """A seat was handed more work than its lanes."""


def queue_ready(tasks: list[dict]) -> list[str]:
    ready = []
    for task in tasks:
        blockers = task.get("blockers") or []
        if blockers and all(item.get("done") for item in blockers):
            ready.append(task["id"])
    return ready


def half_buffer(milestone: dict) -> dict:
    if milestone["used"] >= milestone["buffer"] / 2:
        return {"open_task": True, "seat": milestone["owner_seat"]}
    return {"open_task": False, "seat": milestone["owner_seat"]}


def assign(rows: list[dict], lanes: dict[str, int]) -> dict:
    counts = Counter(row["seat"] for row in rows)
    for seat, count in counts.items():
        if count > lanes.get(seat, 0):
            raise DispatchError(seat)
    return {"seats": dict(counts)}


def slip_notices(origin: str, edges: list[dict], briefs: list[dict]) -> list[dict]:
    direct = {edge["to"] for edge in edges if edge["from"] == origin}
    updated = []
    for brief in briefs:
        copy = dict(brief)
        if copy["council"] in direct:
            copy["text"] = copy["text"] + "\nSlip: " + origin + " moved."
        updated.append(copy)
    return updated


def clear_alt(members: list[str], finished: str) -> dict:
    if finished not in members:
        return {"cleared": False, "parked": []}
    return {"cleared": True, "parked": [member for member in members if member != finished]}
