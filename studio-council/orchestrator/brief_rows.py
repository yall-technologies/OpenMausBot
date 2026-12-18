"""Build a worker brief from rows, and keep the Owner's words in the ledger first."""

import hashlib

from orchestrator.conduct import card
from orchestrator.db.ids import new_id
from orchestrator.db import memory_io
from orchestrator.db.list_ledger import list_rows
from orchestrator.ledger_writer import add
from orchestrator.owner_card import SECTIONS

PARTS = ("task", "tests", "catalog", "memory", "ledger", "cards")
LIMITS = {"soul": 600, "brief": 3000, "pack": 2400, "result": 300}


def compile_brief(parts: dict) -> dict:
    extra = set(parts) - set(PARTS)
    if extra:
        raise ValueError("a brief holds only the task, tests, catalog, memory, ledger, and the two cards")
    missing = [name for name in PARTS if name not in parts]
    if missing:
        raise ValueError("a brief is missing " + missing[0])
    return {name: parts[name] for name in PARTS}


def worker_input(rows: list[dict]) -> list[dict]:
    for row in rows:
        if "transcript" in row:
            raise ValueError("workers pass results only through the database")
    return list(rows)


def next_run(rows: list[dict]) -> dict:
    return {"rows": list(rows), "conversation": []}


def learn(conn, lines: list[str], now: str, owner: str, source: str) -> list[str]:
    kept = lines[:3]
    ids = []
    for line in kept:
        row_id = new_id()
        memory_io.insert_memory(conn, row_id, "lesson", line, line, owner, source, line, now, "unproven")
        ids.append(row_id)
    return ids


def keep_transcript(conn, text: str) -> str:
    if not memory_io.has_body(conn, text) and text not in {row["quote"] for row in list_rows(conn)}:
        raise ValueError("a transcript fact needs a matching row")
    return text


def hear_owner(conn, message: str, said_at: str) -> str:
    return add(conn, "owner.words", message, message, message, "fact", said_at)


def say_about(conn, ledger_id: str, statement: str) -> str:
    quote = next(row["quote"] for row in list_rows(conn) if row["id"] == ledger_id)
    if quote not in statement:
        raise ValueError("a statement about the Owner quotes the row")
    return statement


def lesson_for(conn, words: str) -> list[str]:
    return memory_io.search_lessons(conn, words)


def cited_sections(prd: str, cites: list[str], *, whole: bool) -> dict:
    if whole or not cites:
        raise ValueError("no agent loads STUDIO_PRD.md whole")
    chunks = []
    for block in prd.split("\n## "):
        title = block.splitlines()[0].replace("## ", "").strip()
        if any(cite in title for cite in cites):
            chunks.append(block.strip())
    if len(chunks) != len(cites):
        raise ValueError("a brief carries only the sections its task cites")
    return {"sections": chunks, "hash": hashlib.sha256(prd.encode()).hexdigest()}


def standard(agent: str, agents: set[str]) -> dict:
    if agent not in agents:
        raise KeyError(agent)
    return {"agent": agent, "conduct": card(), "owner": "\n".join(title for _key, title in SECTIONS)}


def hand_back(failures: int, reason: str) -> dict:
    if failures < 1:
        raise ValueError("a failed check has a reason")
    target = "agent" if failures == 1 else "andy"
    return {"to": target, "reason": reason, "stop": False}


def over_limit(kind: str, text: str) -> bool:
    return len(text.split()) > LIMITS[kind]
