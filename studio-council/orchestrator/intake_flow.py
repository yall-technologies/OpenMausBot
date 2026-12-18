"""Capture, ledger, receipt, then route. A reply model is never called from here."""

import json
import time
from datetime import datetime, timedelta

from orchestrator.db.ids import new_id
from orchestrator.intake_card import business_card, card_body, is_technical
from orchestrator.ledger_writer import add as write_ledger
from orchestrator.intake_listener import accept
from orchestrator.intake_router import ask_text, decide, matching_item, ordered
from orchestrator.intake_splitter import split_message
from orchestrator.receipt import back_by, receipt_line
from orchestrator.scheduler import parse_schedule
from orchestrator.workspace import create_worktree


def _slug(text: str) -> str:
    letters = "".join(ch for ch in text.lower() if ch.isalnum())
    return (letters or "idea")[:40].ljust(3, "x")


def _candidates(studio) -> list[dict]:
    return [
        {"slug": row["slug"], "summary": f"{row['title']} {row['summary']}"}
        for row in studio.control.workspaces()
    ]


def _merged_sources(item: dict, message_id: str) -> list[str]:
    current = json.loads(item["source_message_ids"])
    if message_id not in current:
        current.append(message_id)
    return current


def route_piece(studio, piece: dict, message: dict, now: str, profile_text: str, timeout_seconds: int) -> dict:
    merged, score = matching_item(piece["text"], studio.inbox.open_items())
    if merged is not None:
        studio.inbox.merge_sources(merged["id"], _merged_sources(merged, message["message_id"]))
        return {"action": "merge", "item_id": merged["id"], "score": score}
    if piece["kind"] == "question" and is_technical(piece["text"]):
        studio.inbox.post(new_id(), "andy", "Refused a technical question.", "refusal", now, message["thread_id"])
        return {"action": "refused"}
    if piece["kind"] == "schedule":
        parsed = parse_schedule(piece["text"], datetime.fromisoformat(now))
        schedule_id = new_id()
        studio.schedules.add(
            schedule_id, None, piece["text"], parsed["when_iso"], parsed["cron"], "andy", parsed["kind"], parsed["state"],
        )
        if parsed["state"] == "reported":
            studio.inbox.post(new_id(), "andy", parsed["reason"], "schedule_report", now, message["thread_id"])
        return {"action": "schedule", "id": schedule_id, "state": parsed["state"]}
    scored = ordered(piece["text"], _candidates(studio))
    best = scored[0][1] if scored else None
    best_score = scored[0][0] if scored else 0.0
    second_score = scored[1][0] if len(scored) > 1 else 0.0
    action = decide(best_score, second_score, piece["kind"])
    if action == "pending" and best is not None:
        item_id = new_id()
        studio.inbox.file_item(item_id, piece["kind"], piece["text"], best["slug"], [message["message_id"]])
        return {"action": "pending", "workspace": best["slug"], "item_id": item_id, "score": best_score}
    if action == "create":
        slug = _slug(piece["text"])
        if studio.control.workspace(slug):
            slug = _slug(piece["text"] + "extra")
        create_worktree(studio.control, slug, piece["text"][:40], piece["text"], studio.horse, studio.worktrees, now)
        studio.control.add_milestone(new_id(), slug, 1, "Build from defaults")
        card = business_card(profile_text)
        body = card_body(card)
        if body:
            studio.inbox.post(new_id(), "owner", body, "card", now, message["thread_id"])
        return {"action": "create", "workspace": slug, "questions": len(card["questions"]), "card": card}
    first = scored[0][1]["slug"] if scored else "something"
    second_name = scored[1][1]["slug"] if len(scored) > 1 else "something"
    top = best["slug"] if best else first
    question = ask_text(first, second_name)
    due = (datetime.fromisoformat(now) + timedelta(seconds=timeout_seconds)).isoformat(timespec="seconds")
    studio.inbox.ask(new_id(), message["thread_id"], question, top, piece["text"], piece["kind"], message["message_id"], now, due)
    studio.inbox.post(new_id(), "owner", question, "ask", now, message["thread_id"])
    return {"action": "ask", "question": question, "top": top}


def file_due_asks(studio, now: str) -> list[str]:
    filed = []
    for ask in studio.inbox.open_asks():
        if ask["due_at"] and ask["due_at"] <= now:
            item_id = new_id()
            studio.inbox.file_item(item_id, ask["piece_kind"] or "note", ask["piece_text"], ask["top_slug"], [ask["source_message_id"]])
            studio.inbox.answer_ask(ask["id"], "default", now)
            filed.append(item_id)
    return filed


def _status_text(rows: list[dict]) -> str:
    if not rows:
        return "No ideas yet."
    lines = []
    for row in rows:
        lines.append(
            f"{row['workspace']}: milestone {row['milestone']}; state {row['state']}; "
            f"last proof {row['last_proof']}; next {row['next_step']}; forecast {row['forecast_date']}"
        )
    return "\n".join(lines)


def ingest(studio, message: dict, now: str, profile_text: str = "", terms: dict | None = None, timeout_seconds: int = 1800, model=None) -> dict:
    decision = accept(message)
    if not decision["take"]:
        return {"captured": False, "reason": decision["writer"]}
    with studio.unit.transaction():
        inserted = studio.inbox.capture(
            message["message_id"], message["thread_id"], message["author"], message["body"],
            message["source"], now, decision["panic"],
        )
        if not inserted:
            return {"captured": False, "reason": "replay"}
        write_ledger(studio.unit.conn, "intake", message["body"], message["body"], message["body"], "fact", now, message["message_id"])
        if decision["panic"] is not None:
            named = decision["panic"].split()[0] if decision["panic"] != "last" else ""
            if named and studio.control.workspace(named):
                studio.control.pause_workspace(named)
            return {"captured": True, "panic": decision["panic"], "model_called": False}
        if "what" in message["body"].lower() and "status" in message["body"].lower():
            table = studio.control.status()
            studio.inbox.post(new_id(), "andy", _status_text(table), "status", now, message["thread_id"])
            return {"captured": True, "status": table, "model_called_for_reply": False}
        started = time.perf_counter()
        pieces = split_message(message["body"], terms or {}, model)
        line = receipt_line(len(pieces), back_by(now[11:16], len(pieces)))
        studio.inbox.receipt(new_id(), message["message_id"], time.perf_counter() - started, line, None, now)
        studio.inbox.post(new_id(), "owner", line, "receipt", now, message["thread_id"])
        routed = [route_piece(studio, piece, message, now, profile_text, timeout_seconds) for piece in pieces]
    return {"captured": True, "pieces": pieces, "receipt": line, "routed": routed, "model_called_for_reply": False}
