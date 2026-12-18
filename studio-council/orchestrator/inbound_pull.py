"""One job: pull waiting inbound events into one inbox item each, oldest first."""

from orchestrator.db import inbound_io


def pull(conn, pulled_at: str) -> list[str]:
    pulled = []
    for event_id, source, kind, _received, payload in inbound_io.waiting(conn):
        if not inbound_io.item_exists(conn, event_id):
            inbound_io.insert_item(conn, event_id, kind or "note", payload, source)
        inbound_io.mark_pulled(conn, event_id, pulled_at)
        pulled.append(event_id)
    return pulled
