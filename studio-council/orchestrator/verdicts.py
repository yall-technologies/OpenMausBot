"""Count an Owner verdict only from an explicit phrase."""

import json
import sqlite3
from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.insert_verdict import insert_verdict

PHRASES = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "verdict_phrases.json").read_text())
PROFANITY = {"damn", "shit", "fuck"}


def record(conn: sqlite3.Connection, message_id: str, target_id: str, words: str, created_at: str) -> bool:
    tokens = {word.strip(".,!?").lower() for word in words.split()}
    if tokens and tokens <= PROFANITY:
        return False
    hit = next((phrase for phrase in PHRASES if phrase in words.lower()), None)
    if not hit:
        return False
    verdict = hit if hit in {"right", "partly", "wrong"} else "wrong"
    insert_verdict(conn, new_id(), message_id, target_id, verdict, words, created_at)
    return True
