"""Build a context pack from rows already stored. No model call."""

from datetime import datetime, timedelta


def build(thread: list[str], other: list[str], recall: list[str]) -> dict:
    entries = thread[-30:] + other + recall[:5]
    tokens = sum(len(entry.split()) for entry in entries)
    if tokens > 2000:
        raise ValueError("pack over 2000 tokens")
    return {"entries": entries, "tokens": tokens, "ids": [f"e{i}" for i in range(len(entries))]}


def allow_model_call(pack_id: str | None) -> None:
    if not pack_id:
        raise PermissionError("no pack row")


def recent(messages: list[dict], now: str) -> list[str]:
    cutoff = datetime.fromisoformat(now) - timedelta(hours=24)
    return [row["text"] for row in messages if datetime.fromisoformat(row["at"]) >= cutoff]


def _hits(rows: list[str], message: str) -> list[str]:
    words = [word for word in message.lower().split() if len(word) > 3]
    return [row for row in rows if any(word in row.lower() for word in words)]


def assemble(owner_card: str, thread: list[str], other: list[str], workspace: dict, recall: list[str], ledger: list[str], ideas: list[dict], message: str) -> dict:
    entries = [{"id": "owner-card", "kind": "owner-card", "text": owner_card}]
    for index, text in enumerate(thread[-30:]):
        entries.append({"id": f"thread-{index}", "kind": "thread", "text": text})
    for index, text in enumerate(other):
        entries.append({"id": f"other-{index}", "kind": "other", "text": text})
    state = " | ".join([workspace["status"], workspace["open_items"], workspace["last_proof"], workspace["complaints"]])
    entries.append({"id": "workspace", "kind": "workspace", "text": state})
    kept = recall[:5]
    for index, text in enumerate(kept):
        entries.append({"id": f"recall-{index}", "kind": "recall", "text": text})
    for index, text in enumerate(_hits(ledger, message)):
        entries.append({"id": f"ledger-{index}", "kind": "ledger", "text": text})
    for index, idea in enumerate(_hits([row["title"] for row in ideas], message)):
        state_name = next(row["state"] for row in ideas if row["title"] == idea)
        entries.append({"id": f"idea-{index}", "kind": "idea", "text": idea, "state": state_name})
    tokens = sum(len(entry["text"].split()) for entry in entries)
    if tokens > 2400:
        raise ValueError("pack over 2400 tokens")
    return {"entries": entries, "tokens": tokens, "recall": kept}


def record(conn, message_id: str, bot: str, built_at: str, pack: dict, query: str) -> str:
    from orchestrator.db.ids import new_id
    from orchestrator.db.pack_io import insert_pack, insert_recall
    pack_id = new_id()
    insert_recall(conn, pack_id, query, ",".join(pack["recall"]), built_at)
    insert_pack(conn, pack_id, message_id, bot, built_at, ",".join(entry["id"] for entry in pack["entries"]), pack["tokens"])
    return pack_id


def call_model(conn, pack_id: str | None, called_at: str) -> None:
    from orchestrator.db.pack_io import pack_time
    allow_model_call(pack_id)
    built = pack_time(conn, pack_id)
    if called_at < built:
        raise ValueError("model call before the pack")
