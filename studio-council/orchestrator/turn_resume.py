"""Resume a turn from stored stages. A killed call is retried, not stored twice."""

import hashlib

from orchestrator.cloud_seats import MODELS
from orchestrator.db.turn_stage_store import count_stages, read_stage, write_stage


def turn_id(thread_id: str, message_id: str) -> str:
    return hashlib.sha256(f"{thread_id}\n{message_id}".encode()).hexdigest()


def run_stage(conn, turn_id_value: str, stage: int, seat: str, model: str, call) -> dict:
    stored = read_stage(conn, turn_id_value, stage, seat)
    if stored and stored["state"] == "valid":
        return {"output": stored["output"], "ran": False, "model": stored["model"], "substitute_for": stored["substitute_for"]}
    tries = 0
    last_error = None
    while tries < 3:
        tries += 1
        try:
            output = call()
            write_stage(conn, turn_id_value, stage, seat, model, output, "valid", None, tries)
            return {"output": output, "ran": True, "model": model, "tries": tries}
        except RuntimeError as exc:
            last_error = exc
    raise last_error


def stand_in(down: str, seated: set[str]) -> dict:
    for model in MODELS:
        if model != down and model not in seated:
            return {"model": model, "substitute_for": down}
    return {"model": "gpt-oss-120b", "substitute_for": down}


def resend(conn, thread_id: str, message_id: str) -> dict:
    key = turn_id(thread_id, message_id)
    if count_stages(conn, key):
        return {"turn_id": key, "started": False}
    return {"turn_id": key, "started": True}
