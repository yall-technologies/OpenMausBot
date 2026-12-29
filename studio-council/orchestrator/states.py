"""Claim one queued event, and return a dead lease to the queue."""

from orchestrator.db.claim_event import claim_event
from orchestrator.db.reclaim_events import reclaim_events


def claim(conn, me: str, now: str, lease_until: str, payload_only: bool = False) -> str | None:
    return claim_event(conn, me, now, lease_until, payload_only)


def reclaim(conn, now: str) -> int:
    return reclaim_events(conn, now)
