"""One job: say when a heartbeat is 11 minutes stale and when it returns."""

from datetime import datetime

from orchestrator.db import watch_io


def _minutes(earlier: str, later: str) -> float:
    start = datetime.strptime(earlier, "%Y-%m-%d %H:%M:%S")
    end = datetime.strptime(later, "%Y-%m-%d %H:%M:%S")
    return (end - start).total_seconds() / 60


def watch(conn, last_seen: str, now: str, was_down: bool) -> str | None:
    late = _minutes(last_seen, now) > 10
    if late and not was_down:
        watch_io.add_alert(conn, "stale-" + now, "heartbeat", "heartbeat is stale", now)
        return "stale"
    if was_down and not late:
        watch_io.add_alert(conn, "back-" + now, "heartbeat", "heartbeat returned", now)
        return "returned"
    return None
