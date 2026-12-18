"""Write a ledger row only when the quote is in the source message. Never use qwen3-8b."""

from orchestrator.db.write_owner_ledger import write_owner_ledger


def extract(model: str) -> None:
    if model == "qwen3-8b":
        raise ValueError("qwen3-8b is never the extractor")


def add(conn, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str, source_message: str | None = None) -> str:
    return write_owner_ledger(conn, topic, statement, quote, source, kind, said_at, source_message)
