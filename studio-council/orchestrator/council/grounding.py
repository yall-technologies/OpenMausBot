"""Stage 0: read the caller's messages and build the context pack by code."""

from orchestrator import context_pack, owner_card
from orchestrator.db import council_turn_io
from orchestrator.db.list_ledger import current
from orchestrator.db.list_workspaces import list_workspaces
from orchestrator.db.pack_io import insert_pack
from orchestrator.harness import HARNESS, load_plugin
from orchestrator.size_rule import fit_pack

PACK_WORDS = 1200


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") in ("text", "input_text")]
        return "\n".join(part for part in parts if part)
    return ""


def conversation(messages) -> list[dict]:
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    kept = []
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("each message must be an object")
        role = message.get("role")
        text = message_text(message.get("content"))
        if role == "developer":
            role = "system"
        if role in ("system", "user", "assistant") and text.strip():
            kept.append({"role": role, "content": text})
    if not any(message["role"] == "user" for message in kept):
        raise ValueError("messages hold no user text")
    return kept


def last_user(messages: list[dict]) -> str:
    text = next(message["content"] for message in reversed(messages) if message["role"] == "user")
    # MausBot puts its context note ahead of the user's words and ends it with this clock line.
    at = text.rfind("Current time when this message was sent: ")
    if at >= 0:
        _clock, sep, rest = text[at:].partition("\n\n")
        if sep and rest.strip():
            return rest
    return text


def _words(text: str) -> set[str]:
    return {word.strip(".,:;!?()\"'").lower() for word in text.split() if len(word) > 3}


def _relevant(rows: list[str], ask: str, budget: int) -> list[str]:
    wanted = _words(ask)
    scored = [(len(wanted & _words(row)), index, row) for index, row in enumerate(rows)]
    ranked = [{"text": row, "tokens": len(row.split()), "rank": score} for score, _index, row in sorted(scored, reverse=True) if score]
    return [row["text"] for row in fit_pack(ranked[:20], budget)]


def _card(ledger: list[dict]) -> str:
    try:
        return owner_card.render(ledger)
    except ValueError:
        return ""


def ground(conn, council: str, messages: list[dict], turn_id: str, now: str) -> dict:
    ask = last_user(messages)
    plugin = load_plugin(HARNESS / f"{council}.json")
    ledger, memory, spaces = [], [], []
    state = {"status": "no tracker attached", "open_items": "unknown", "last_proof": "unknown", "complaints": "unknown"}
    if conn is not None:
        ledger = current(conn)
        memory = [body for _id, body in council_turn_io.memory_rows(conn)]
        spaces = [f"{row['slug']}: {row['state']}" for row in list_workspaces(conn)]
        state = {
            "status": "; ".join(spaces[:10]) or "no workspaces yet",
            "open_items": f"{council_turn_io.open_inbox(conn)} open inbox items",
            "last_proof": council_turn_io.last_result(conn),
            "complaints": f"{council_turn_io.open_complaints(conn)} open complaints",
        }
    card = _card(ledger) or "\n".join(plugin["role_cards"])
    recall = _relevant(memory, ask, PACK_WORDS // 2)[:5]
    statements = _relevant([f"{row['statement']} ({row['id']})" for row in ledger if not row.get("core")], ask, PACK_WORDS // 2)
    pack = context_pack.assemble(card, [], [], state, recall, statements, [], ask)
    pack_id = turn_id
    if conn is not None:
        insert_pack(conn, pack_id, turn_id, council, now, ",".join(entry["id"] for entry in pack["entries"]), pack["tokens"])
        council_turn_io.set_pack(conn, turn_id, pack_id)
        context_pack.call_model(conn, pack_id, now)
    packet = "\n".join(f"[{entry['id']}] {entry['text']}" for entry in pack["entries"] if entry["kind"] != "owner-card")
    return {"pack_id": pack_id, "card": card, "packet": packet, "ask": ask, "recall": recall}
