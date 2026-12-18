"""A not-found claim stands only after every listed source was searched."""

import json
from pathlib import Path

SOURCES = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "sources.json").read_text())


def places(kind: str) -> list[str]:
    if kind not in SOURCES:
        raise KeyError(kind)
    return list(SOURCES[kind])


def judge(reply: str, *, kind: str, subject: str, searched: list[str], folders: list[str], ledger: list[str]) -> dict:
    wanted = places(kind)
    missing = [place for place in wanted if place not in searched]
    folded = reply.lower()
    claims_empty = "found nothing" in folded or "there's no" in folded or "there is no" in folded
    if not claims_empty:
        raise ValueError("the reply is not a not-found claim")
    needle = subject.lower()
    located = any(needle in folder.lower() for folder in folders) or any(needle in row.lower() for row in ledger)
    if missing or located:
        return {"ok": False, "reason": "not_found_unproven", "missing": missing, "searched": list(searched)}
    return {"ok": True, "reason": "miss", "searched": list(wanted)}
