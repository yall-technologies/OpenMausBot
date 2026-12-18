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


def finish_phone(conn, message_id: str, answer_text: str) -> dict:
    reply_io.set_claim(conn, message_id, "answered", json.dumps([answer_text]))
    return {"spoken": answer_text, "state": "answered"}


def interrupt(conn, message_id: str, first: str, second: str) -> dict:
    reply_io.set_claim(conn, message_id, "cancelled", None)
    return {"spoken": f"{first} {second}".strip(), "state": "answered"}


def bare_yes(conn, words: str) -> str | None:
    if words.strip().lower() not in BARE:
        return None
    open_rows = reply_io.open_questions(conn)
    if len(open_rows) <= 1:
        return None
    names = "; ".join(row["text"] for row in open_rows)
    return f"Which of these: {names}?"
