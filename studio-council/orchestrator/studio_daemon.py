"""Claim one event and send it once."""

from orchestrator.states import claim
from orchestrator.transport import send


def run_once(conn, me: str, now: str, lease_until: str, omb) -> str | None:
    event_id = claim(conn, me, now, lease_until)
    if not event_id:
        return None
    row = conn.execute("SELECT id, thread_id FROM events WHERE id = ?", (event_id,)).fetchone()
    event = {"id": row[0], "thread_id": row[1]}
    thread_id = send(event, omb)
    conn.execute("UPDATE events SET thread_id = ? WHERE id = ?", (thread_id, event_id))
    return event_id
