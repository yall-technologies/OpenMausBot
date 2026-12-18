"""Weekly merge of duplicate memory. Originals stay in the archive."""

from orchestrator.brief_text import similarity
from orchestrator.db.memory_io import archive_version, archived_row, current_memory, mark_superseded
from orchestrator.db.tx import transaction
from orchestrator.memory_store import put


class StewardError(ValueError):
    """The steward run rolled back."""


def run(conn) -> dict:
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


def restore(conn, memory_id: str) -> dict:
    row = archived_row(conn, memory_id)
    if row is None:
        raise StewardError("archive row missing")
    with transaction(conn):
        new_id = put(conn, kind=row["kind"], title=row["title"], body=row["body"], trust=row["trust"] or "unproven")
    return {"id": new_id, "body": row["body"]}
