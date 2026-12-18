"""Stage 0 packet, a revision that touches only objections, and a wrong ask pushed back."""

import hashlib

from orchestrator.cloud_queue import scrub
from orchestrator.db.turn_stage_store import write_stage


def stage0(conn, turn_id: str, packet: str, secrets: list[str]) -> str:
    scrub(packet, secrets)
    digest = hashlib.sha256(packet.encode()).hexdigest()
    write_stage(conn, turn_id, 0, "ground", "qwen3-8b", digest, "valid", None, 1)
    return digest


def revise(draft: dict, objections: list[str]) -> dict:
    revised = dict(draft)
    for name in objections:
        if name not in draft:
            raise KeyError(name)
        revised[name] = draft[name] + " answered"
    return revised


def pushback(wrong: bool, principle: str) -> dict:
    if not wrong:
        return {"no": False, "why": "", "putt": ""}
    return {
        "no": True,
        "why": "the ask is wrong because " + principle,
        "putt": "ship the smaller change that meets " + principle,
    }


def settle(run_check) -> dict:
    result = run_check()
    if result not in {"pass", "fail"}:
        raise ValueError("a disagreement is settled by running the check")
    return {"settled_by": "check", "result": result}
