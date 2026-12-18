"""Park a turn only when its seat cannot be filled, then retry every 15 minutes and tell Andy."""

from orchestrator.db.park_io import park, parked


def hold(conn, turn_id: str, seat: str, filled: bool, now: str) -> dict:
    if filled:
        raise ValueError("a filled seat is not parked")
    park(conn, turn_id, seat, 15, "andy", now)
    row = parked(conn, turn_id)
    if row["retry_minutes"] != 15 or row["told"] != "andy":
        raise ValueError("a parked turn retries every 15 minutes and tells Andy")
    return row
