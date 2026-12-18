"""Merge, replace, re-check, and archive memory. Never delete a row."""

from datetime import datetime

from orchestrator.db import memory_io
from orchestrator.brief_text import similarity
from orchestrator.db.memory_io import archive_version, archived_row, current_memory, mark_superseded
from orchestrator.db.tx import transaction
from orchestrator.memory_store import put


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


class StewardError(ValueError):
    """The steward run rolled back."""


def restore(conn, memory_id: str) -> dict:
    row = archived_row(conn, memory_id)
    if row is None:
        raise StewardError("archive row missing")
    with transaction(conn):
        new_id = put(conn, kind=row["kind"], title=row["title"], body=row["body"], trust=row["trust"] or "unproven")
    return {"id": new_id, "body": row["body"]}


def merge_similar(conn) -> dict:
    with transaction(conn):
        rows = list(current_memory(conn))
        used = set()
        merged = 0
        for index, left in enumerate(rows):
            if left["id"] in used:
                continue
            for right in rows[index + 1:]:
                if right["id"] in used:
                    continue
                if similarity(f"{left['title']} {left['body']}", f"{right['title']} {right['body']}") < 0.92:
                    continue
                if left["kind"] == "owner_decision" or right["kind"] == "owner_decision":
                    raise StewardError("merge would hide an owner decision")
                successor = put(
                    conn, kind=left["kind"], title=left["title"], body=left["body"],
                    trust=left["trust"] or "unproven", workspace=left["workspace"] or "",
                )
                reason = "merged duplicate"
                for row in (left, right):
                    archive_version(conn, row["id"], row["title"], row["body"], row["kind"], row["trust"] or "", successor, reason)
                    mark_superseded(conn, row["id"], successor, reason)
                    used.add(row["id"])
                merged += 1
                break
    return {"merged": merged}
