"""Plug a parked idea back in. The archive row stays."""

from orchestrator.db.idea_io import count_meta, get_meta, insert_parked, insert_work, mark_plugged, set_state
from orchestrator.ledger_writer import add

REQUIRED = ("idea", "source", "why", "bring_back", "tags", "replug")


def accept_cut(row: dict) -> dict:
    missing = [key for key in REQUIRED if not row.get(key)]
    if missing:
        raise ValueError("a cut needs tags and replug")
    return row


def plug(conn, idea_id: str, message: str, lookup_id: str, now: str) -> dict:
    folded = " ".join(message.lower().split())
    if folded not in {"yes", "yes."}:
        raise ValueError("plug back in starts from yes")
    hit = get_meta(conn, idea_id)
    if hit is None or hit["shelf"] != "archive":
        raise LookupError(idea_id)
    before = count_meta(conn)
    work_id = insert_work(conn, idea_id, hit["replug"], hit["title"])
    set_state(conn, idea_id, "planned")
    parked_id = insert_parked(conn, idea_id, "returned", now, hit["replug"])
    ledger_id = add(conn, f"idea.{idea_id}", f"{idea_id} is planned", "yes", message, "decision", now)
    mark_plugged(conn, lookup_id)
    return {"work_id": work_id, "phase": hit["replug"], "state": "planned", "parked_id": parked_id, "ledger_id": ledger_id, "rows": count_meta(conn), "before": before}


def finish(conn, idea_id: str, now: str) -> dict:
    before = count_meta(conn)
    set_state(conn, idea_id, "back_in")
    hit = get_meta(conn, idea_id)
    return {"state": hit["state"], "at": now, "rows": count_meta(conn), "before": before}
