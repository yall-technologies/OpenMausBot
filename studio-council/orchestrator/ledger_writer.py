"""Write a ledger row only when the quote is in the source message. Never use qwen3-8b."""

import sqlite3
from pathlib import Path

from orchestrator.db.extract_log import insert_extract
from orchestrator.db.ids import new_id
from orchestrator.db.insert_ledger import insert_ledger
from orchestrator.db.list_ledger import list_rows, mark_topic_core
from orchestrator.db.set_ledger_core import set_ledger_core
from orchestrator.owner_card import write_card
from orchestrator.router import pick

CORE_KINDS = {"principle", "correction"}


def extract(model: str) -> None:
    if model == "qwen3-8b":
        raise ValueError("qwen3-8b is never the extractor")


def route_extract(cell: list[dict], *, council: str) -> dict:
    choice = pick(cell, risk="high", needs_vision=False, cloud_up={row["model"] for row in cell}, council=council, offline=False, index=1)
    extract(choice["model"])
    return {"model": choice["model"], "task_kind": "ledger_extract", "risk": "high"}


def add(conn: sqlite3.Connection, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str, source_message: str | None = None, *, core: int | None = None, card_path: Path | None = None) -> str:
    folded_quote = " ".join(quote.lower().split())
    folded_source = " ".join(source.lower().split())
    if not folded_quote or folded_quote not in folded_source:
        raise ValueError("quote is not in the source message")
    row_id = new_id()
    insert_ledger(conn, row_id, topic, statement, quote, source_message or source, kind, said_at)
    if core is None:
        core = 1 if kind in CORE_KINDS else 0
    if core:
        set_ledger_core(conn, row_id, 1)
    if card_path is not None:
        write_card(card_path, list_rows(conn))
    return row_id


def note_empty(conn: sqlite3.Connection, message_id: str, logged_at: str) -> str:
    return insert_extract(conn, message_id, "no_statement", logged_at)


def cite_topic(conn: sqlite3.Connection, topic: str, packs: int) -> int:
    if packs < 5:
        return 0
    return mark_topic_core(conn, topic)
