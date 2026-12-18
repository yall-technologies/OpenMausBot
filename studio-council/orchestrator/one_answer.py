"""One job: one delivered answer per Owner message, and one question when several are open."""

import json
from pathlib import Path

from orchestrator.db import reply_claims as reply_io

HOLDING = Path(__file__).resolve().parents[1] / "control" / "holding_lines.json"
BARE = {"yes", "yeah, that's fine", "do it", "no"}


def holding_lines() -> list[str]:
    return json.loads(HOLDING.read_text())


def _stored(reply_id: str | None) -> list[str]:
    if not reply_id:
        return []
    try:
        parsed = json.loads(reply_id)
    except json.JSONDecodeError:
        return []
    return parsed if isinstance(parsed, list) else []


def answer(conn, message_id: str, bot: str, text: str, cited: list[str], when: str) -> dict:
    row = reply_io.claim_row(conn, message_id)
    if row is None:
        reply_io.claim(conn, message_id, bot, when)
        reply_io.set_claim(conn, message_id, "answered", json.dumps(cited))
        return {"delivered": text, "dropped": 0, "addition": False}
    fresh = [item for item in cited if item not in _stored(row["reply_id"])]
    if not fresh:
        return {"delivered": None, "dropped": 1, "addition": False}
    reply_io.set_claim(conn, message_id, "answered", json.dumps(_stored(row["reply_id"]) + fresh))
    return {"delivered": text, "dropped": 0, "addition": True}


def phone(conn, message_id: str, text: str, when: str) -> dict:
    row = reply_io.claim_row(conn, message_id)
    if row is None:
        reply_io.claim(conn, message_id, "andy-voice", when)
        row = reply_io.claim_row(conn, message_id)
    if row["state"] == "holding" and text not in holding_lines():
        return {"spoken": None, "state": "holding"}
    if row["state"] == "holding":
        return {"spoken": text, "state": "holding"}
    return {"spoken": text, "state": row["state"]}


def finish_phone(conn, message_id: str, answer_text: str, *, pack_id: str | None = None, gate_ok: bool = False) -> dict:
    if not pack_id or not gate_ok:
        raise PermissionError("answer only after the pack and the gate")
    reply_io.set_claim(conn, message_id, "answered", json.dumps([answer_text]))
    return {"spoken": answer_text, "state": "answered"}


def interrupt(conn, message_id: str, first: str, second: str) -> dict:
    reply_io.set_claim(conn, message_id, "cancelled", None)
    return {"spoken": f"{first} {second}".strip(), "state": "answered"}


def bare_yes(conn, words: str, when: str = "2026-12-18 01:00:00"):
    if words.strip().lower() not in BARE:
        return None
    open_rows = reply_io.open_questions(conn)
    if len(open_rows) == 1:
        reply_io.answer_question(conn, open_rows[0]["id"], words)
        from orchestrator.db.turn_event import start_turn
        start_turn(conn, "yes-" + open_rows[0]["id"], when)
        return {"started": True, "question": open_rows[0]["text"]}
    if len(open_rows) > 1:
        names = "; ".join(row["text"] for row in open_rows)
        return f"Which of these: {names}?"
    return None


def speak_council(status_line: str, reply: str, action_id: str) -> dict:
    if not status_line or not action_id:
        raise ValueError("the phone line says once what is running")
    return {"spoken": reply, "status": status_line, "action_id": action_id}


def write_ledger(*_args) -> None:
    raise PermissionError("the phone line writes nothing to the ledger")
