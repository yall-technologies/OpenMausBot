"""Claim one event and record the thread id from a single send."""

from orchestrator.db.finish_event import finish_event
from orchestrator.db.read_event import read_event
from orchestrator.states import claim


def run_once(conn, me: str, now: str, lease_until: str, omb) -> str | None:
    event_id = claim(conn, me, now, lease_until)
    if not event_id:
        return None
    event = read_event(conn, event_id)
    if event["thread_id"]:
        return event_id
    thread_id = omb(event_id)
    if not thread_id:
        raise RuntimeError("the send did not return a thread id")
    finish_event(conn, event_id, "done", thread_id, 0, now)
    return event_id
