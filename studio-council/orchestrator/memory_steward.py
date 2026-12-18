"""Merge, replace, re-check, and archive memory. Never delete a row."""

from datetime import datetime

from orchestrator.db import memory_io


def _moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace(" ", "T"))


def merge_exact(conn) -> int:
    seen: dict[str, str] = {}
    merged = 0
    for row in memory_io.live_bodies(conn):
        if row["body"] in seen:
            memory_io.mark_replaced(conn, row["id"], seen[row["body"]])
            merged += 1
        else:
            seen[row["body"]] = row["id"]
    return merged


def replace_topics(conn) -> int:
    marked = 0
    for topic in memory_io.live_topics(conn):
        current = memory_io.current_topic(conn, topic)
        if len(current) < 2:
            continue
        newest = current[-1]["id"]
        for older in current[:-1]:
            memory_io.mark_replaced(conn, older["id"], newest)
            marked += 1
    return marked


def recheck_aged(conn, now: str) -> list[str]:
    queued = []
    moment = _moment(now)
    for row in memory_io.aged_facts(conn):
        if (moment - _moment(row["checked_at"])).total_seconds() > row["ttl_seconds"]:
            memory_io.queue_recheck(conn, row["key"], now)
            queued.append(row["key"])
    return queued


def archive_unused(conn, now: str) -> list[str]:
    archived = []
    for row_id in memory_io.unused(conn):
        memory_io.archive_fact(conn, row_id, now)
        archived.append(row_id)
    return archived


def run(conn, now: str) -> str:
    merge_exact(conn)
    replace_topics(conn)
    recheck_aged(conn, now)
    archive_unused(conn, now)
    return "memory steward ran"
