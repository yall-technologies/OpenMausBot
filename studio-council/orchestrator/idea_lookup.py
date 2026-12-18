"""Label an idea and answer from the index before the reply is written."""

from orchestrator.db.idea_io import insert_lookup, mark_miss
from orchestrator.db.root_cause_io import insert_cause
from orchestrator.idea_index import find

MARKS = ("what about", "can we", "we should", "did we ever")


def label(text: str) -> str:
    folded = text.lower()
    if any(mark in folded for mark in MARKS):
        return "idea"
    return "ask"


def _kind(hit: dict | None) -> str:
    if hit is None:
        return "new"
    return hit["shelf"] if hit["shelf"] in {"archive", "plan", "built"} else "new"


def line_for(hit: dict) -> str:
    if hit["shelf"] == "archive":
        why = hit["why"]
        place = hit["replug"]
        if hit.get("first_said_at"):
            opened = f"We talked about this on {hit['first_said_at']}"
        else:
            opened = f"We looked at this in {hit['source_file']}"
        return f"{opened}. It is {hit['state']} ({hit['ref']}): {why}. Want it plugged back in? It goes in at {place}."
    if hit["shelf"] == "plan":
        return f"This is planned: {hit['file']}, {hit['step']}. It lands at the step named there."
    if hit["shelf"] == "built":
        return f"This is already built: {hit['link']}."
    return "This one is new."


def answer(hits: list[dict]) -> str:
    if not hits:
        return "This one is new."
    lines = [line_for(hit) for hit in hits]
    lines.sort(key=len)
    return "\n".join(lines)


def lookup(conn, message: str, message_id: str | None, now: str, *, force: bool = False) -> dict:
    if not force and label(message) != "idea":
        raise ValueError("lookup runs on an idea")
    hits = find(conn, message)
    kind = _kind(hits[0] if hits else None)
    text = answer(hits)
    row_id = insert_lookup(conn, now, message_id, message, [hit["ref"] for hit in hits], kind)
    pack = [{"entry": "seen before", "text": text}] if hits else []
    return {"id": row_id, "label": "idea", "answer": text, "kind": kind, "pack": pack, "hits": hits}


def on_proposal(conn, text: str, now: str) -> dict:
    return lookup(conn, text, None, now, force=True)


def record_miss(conn, lookup_id: str, now: str) -> str:
    mark_miss(conn, lookup_id)
    return insert_cause(
        conn, kind="idea_miss", failure_ref=lookup_id, workspace="studio", role="office",
        tag="idea", method="lookup", evidence={
            "lookup_id": lookup_id, "replay_ids": [lookup_id], "changed": "idea_index",
            "before": "new", "after": "hit",
        }, now=now,
    )
