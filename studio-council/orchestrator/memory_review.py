"""One job: recheck memory rows the night run finds past review_by."""

from orchestrator.db import memory_review_io


def recheck(conn, now: str) -> int:
    rows = memory_review_io.due(conn, now)
    for row in rows:
        memory_review_io.stamp(conn, row[0], now)
    return len(rows)
