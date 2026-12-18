"""A second model family re-reads the day's Owner messages and adds missing ledger rows."""

from orchestrator.cloud_seats import MODELS
from orchestrator.db.list_ledger import list_rows
from orchestrator.ledger_writer import add

FAMILIES = {
    "deepseek-v4.1-flash:1214": "deepseek",
    "kimi-k3.1-pro": "kimi",
    "minimax-m3.1-flash": "minimax",
    "glm-5.4": "glm",
}


def sweep(conn, messages: list[str], extractor: str, reader: str, read, said_at: str) -> dict:
    if extractor not in MODELS or reader not in MODELS:
        raise ValueError("the reader is one of the four cloud models")
    if FAMILIES[extractor] == FAMILIES[reader]:
        raise ValueError("the second reader is a different family")
    known = {row["quote"] for row in list_rows(conn)}
    added = 0
    for message in messages:
        for statement, quote in read(message):
            if quote in known or quote not in message:
                continue
            add(conn, "owner.missed", statement, quote, message, "fact", said_at)
            known.add(quote)
            added += 1
    return {"added": added, "line": f"missed-statement {added}"}
