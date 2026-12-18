"""Turn a schedule phrase into a row, and fire due rows through Andy."""

import re
from datetime import datetime, timedelta

from orchestrator.db.ids import new_id


def _at(now: datetime, weekday: int, hour: int) -> datetime:
    days = (weekday - now.weekday()) % 7
    candidate = now.replace(hour=hour, minute=0, second=0, microsecond=0) + timedelta(days=days)
    if candidate <= now:
        candidate += timedelta(days=7)
    return candidate


def parse_schedule(text: str, now: datetime) -> dict:
    lowered = text.lower()
    if "cannot" in lowered or not text.strip():
        return {"when_iso": None, "cron": None, "kind": "reminder", "state": "reported", "reason": "no fire time: " + (text or "empty")}
    friday = re.search(r"friday at (\d+)", lowered)
    if friday:
        when = _at(now, 4, int(friday.group(1)))
        return {"when_iso": when.isoformat(), "cron": None, "kind": "reminder", "state": "armed", "reason": None}
    if "every monday" in lowered or "every week" in lowered:
        when = _at(now, 0, 9)
        return {"when_iso": when.isoformat(), "cron": "weekly", "kind": "check", "state": "armed", "reason": None}
    due = re.search(r"due on (\d{4}-\d{2}-\d{2})", lowered)
    if due:
        return {"when_iso": f"{due.group(1)}T00:00:00", "cron": None, "kind": "deadline", "state": "armed", "reason": None}
    return {"when_iso": None, "cron": None, "kind": "reminder", "state": "reported", "reason": "no fire time: " + text}


def _stamp(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def fire_due(studio, now: datetime) -> list[str]:
    fired = []
    for row in studio.schedules.all():
        if row["state"] != "armed" or not row["when_iso"]:
            continue
        if datetime.fromisoformat(row["when_iso"]) > now:
            continue
        stamp = _stamp(now)
        if not row["who"]:
            studio.schedules.mark(row["id"], "reported", "no fire time: nobody to tell")
            studio.inbox.post(new_id(), "andy", "no fire time: nobody to tell", "schedule_report", stamp, None)
            fired.append(row["id"])
            continue
        if row["kind"] == "reminder":
            studio.inbox.post(new_id(), "owner", row["what"].splitlines()[0], "reminder", stamp, None)
            studio.schedules.mark(row["id"], "fired")
        elif row["kind"] == "check":
            studio.inbox.post(new_id(), "council", row["what"].splitlines()[0], "brief", stamp, None)
            if row["cron"] == "weekly":
                nxt = datetime.fromisoformat(row["when_iso"]) + timedelta(days=7)
                studio.schedules.mark(row["id"], "armed", None, nxt.isoformat(timespec="seconds"))
            else:
                studio.schedules.mark(row["id"], "fired")
        elif not row["workspace"]:
            studio.schedules.mark(row["id"], "reported", "no fire time: no workspace")
            studio.inbox.post(new_id(), "andy", "no fire time: no workspace", "schedule_report", stamp, None)
        else:
            studio.control.set_deadline(row["workspace"], row["when_iso"])
            studio.control.add_event(new_id(), row["workspace"], "plan", stamp)
            studio.schedules.mark(row["id"], "fired")
        fired.append(row["id"])
    return fired
