"""Correct a false version and replace an older statement."""

import json

from orchestrator.db.statement_io import insert_guess, insert_statement, load_guess, load_statement, mark_replaced
from orchestrator.db.tx import transaction
from orchestrator.paths import ROOT


def truth_version() -> str:
    return json.loads((ROOT / "control" / "versions.json").read_text())["app"]


def correct_version(text: str) -> dict:
    truth = truth_version()
    if "0.1.209" not in text:
        return {"gear2": "", "work": text, "follows": truth}
    gear2 = f"Gear 2: version 0.1.209 was replaced by {truth}."
    return {"gear2": gear2, "work": text.replace("0.1.209", truth), "follows": truth}


def replace_statement(conn, said_at: str, body: str, old_id: str) -> dict:
    with transaction(conn):
        new_id = insert_statement(conn, said_at, body, 0)
        old = load_statement(conn, old_id)
        if old["locked"]:
            return {"flipped": False, "id": new_id, "gear2": "", "older": old["id"]}
        gear2 = f"Gear 2: replaced {old['said_at']} statement {old['id']}."
        mark_replaced(conn, old_id, new_id, gear2)
    return {"flipped": True, "id": new_id, "gear2": gear2, "older": old_id}


def store_statement(conn, said_at: str, body: str, locked: bool) -> str:
    with transaction(conn):
        return insert_statement(conn, said_at, body, int(locked))


def guess_term(conn, term: str, reading: str) -> dict:
    with transaction(conn):
        insert_guess(conn, term, reading, "2026-12-18T00:00:00Z")
    row = load_guess(conn, term)
    return {"term": row["term"], "reading": row["reading"]}
