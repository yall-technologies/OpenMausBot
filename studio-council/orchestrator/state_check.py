"""Re-check a stale fact, refuse an old file hash, and catch a bot up before its first call."""

import hashlib
from datetime import datetime
from pathlib import Path

from orchestrator.db.agent_cursor import cursor_seq, save_cursor
from orchestrator.db.doc_versions import current_hash, save_hash
from orchestrator.db.list_ledger import rows_after
from orchestrator.db.state_facts import read_fact, save_fact

TTL = {"live": 60, "daily": 86400, "stable": 7 * 24 * 3600}


def consider(conn, key: str, now: str, run) -> dict:
    fact = read_fact(conn, key)
    age = _seconds(fact["checked_at"], now)
    if age <= fact["ttl_seconds"]:
        return {"value": fact["value"], "rechecked": False, "aged": False}
    try:
        value = run(fact["checked_by"])
    except OSError:
        return {"value": f"{fact['value']} (as of {fact['checked_at']})", "rechecked": False, "aged": True}
    save_fact(conn, key, value, now, fact["checked_by"], fact["ttl_seconds"])
    return {"value": value, "rechecked": True, "aged": False}


def reread(path: Path, named_hash: str) -> dict:
    body = path.read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    return {"hash": digest, "body": body, "reread": named_hash != digest, "model_called": False}


def remember_file(conn, path: str, digest: str, seen_at: str) -> None:
    save_hash(conn, path, digest, seen_at)


def file_hash(conn, path: str) -> str | None:
    return current_hash(conn, path)


def catch_up(conn, bot: str, card: str, now: str) -> dict:
    if not card.strip():
        raise ValueError("a fresh bot receives the card")
    seq = cursor_seq(conn, bot)
    rows = rows_after(conn, seq)
    if rows:
        save_cursor(conn, bot, rows[-1]["seq"], now)
    return {"before_call": True, "card": card, "rows": rows}


def _seconds(start: str, end: str) -> int:
    return int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds())
