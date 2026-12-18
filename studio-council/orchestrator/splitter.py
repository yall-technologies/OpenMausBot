"""Split one message into pieces. A story starts no work."""

import re

from orchestrator.db.splitter_io import add_fix, add_problem
from orchestrator.db.tx import transaction

STORY = ("for example", "imagine ", "this is like")
AUDIT = ("check it", "fix it", "show where")
COMPLAINT = ("i hate", "this is broken", "complaint:")
VERBS = ("add", "build", "make", "write", "ship", "keep", "use", "stop", "change", "fix", "check", "show")


class SplitError(ValueError):
    def __init__(self, message: str, calls: dict):
        super().__init__(message)
        self.calls = calls


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def _kind(sentence: str) -> str:
    lowered = sentence.lower()
    if any(mark in lowered for mark in STORY):
        return "story"
    if any(mark in lowered for mark in AUDIT):
        return "audit_ask"
    if any(mark in lowered for mark in COMPLAINT):
        return "complaint"
    if sentence.endswith("?"):
        return "question"
    first = lowered.split()[0] if lowered.split() else ""
    if first in VERBS:
        return "order"
    return ""


def split_message(conn, text: str, *, area: str = "product", created_at: str = "2026-12-18T00:00:00Z") -> dict:
    parts = _sentences(text)
    calls = {"small": 1, "cloud": 0}
    if not parts:
        calls["cloud"] = 1
        raise SplitError("orphan", calls)
    pieces = []
    with transaction(conn):
        for sentence in parts:
            kind = _kind(sentence)
            if not kind:
                calls["cloud"] = 1
                raise SplitError("orphan", calls)
            piece = {"text": sentence, "kind": kind, "starts_work": kind != "story"}
            if kind == "complaint":
                problem = add_problem(conn, sentence, area, created_at)
                piece["problem_id"] = problem["id"]
                piece["times"] = problem["times"]
                if problem["times"] >= 2:
                    piece["fix_id"] = add_fix(conn, problem["id"], f"One fix for {area}.", created_at)
            pieces.append(piece)
    covered = {piece["text"] for piece in pieces}
    if any(sentence not in covered for sentence in parts):
        calls["cloud"] = 1
        raise SplitError("orphan", calls)
    return {"pieces": pieces, "calls": calls}


def keep_misread(conn, sentence: str, area: str = "product", created_at: str = "2026-12-18T00:00:00Z") -> dict:
    with transaction(conn):
        problem = add_problem(conn, sentence, area, created_at)
        fix_id = ""
        if problem["times"] >= 2:
            fix_id = add_fix(conn, problem["id"], f"One fix for {area}.", created_at)
    return {"problem_id": problem["id"], "times": problem["times"], "fix_id": fix_id}
