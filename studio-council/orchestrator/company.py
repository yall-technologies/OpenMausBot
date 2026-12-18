"""Who may act, which councils sign, and what blocks a merge."""

import json
from pathlib import Path

from orchestrator.bot_route import COUNCILS

HANDS = ("eng-exec", "qa-exec", "ops-exec")
STEPS = ("ASK", "PLAN", "DECIDE", "BUILD", "TEST", "REVIEW", "MERGE", "DEPLOY", "VERIFY", "RECORD", "AUDIT")
STOPS = {47, 48, 50, 39, 30, 27}
RIPPLE = Path(__file__).resolve().parents[1] / "control" / "ripple.json"
SEATS = {
    "ceo": (1,),
    "office": (2, 3, 4, 54),
    "product": tuple(range(5, 11)),
    "design": tuple(range(11, 18)),
    "architect": (18,),
    "engineering": (19, 20, 21, 22, 23, 24, 26),
    "qa-release": (25, 27),
    "ai-council": tuple(range(28, 33)),
    "growth": tuple(range(33, 38)),
    "money": tuple(range(38, 46)),
    "legal-safety": tuple(range(46, 51)),
    "ops-support": (51, 52, 53),
    "inspector": (),
}


def carry(actor: str, action: str) -> None:
    if actor in COUNCILS and action == "write":
        raise PermissionError("a council never touches a file")
    if actor in HANDS and action == "decide":
        raise PermissionError("hands never decide")
    if action == "call-bot":
        raise PermissionError("no bot calls another bot")


def accept_hands(verdict: str) -> None:
    if verdict != "pass":
        raise ValueError("a hands commit needs a pass review")


def advance(current: str | None, nxt: str) -> None:
    if nxt not in STEPS:
        raise ValueError(nxt)
    if current is None:
        if nxt != "ASK":
            raise ValueError("a step was skipped")
        return
    if STEPS.index(nxt) != STEPS.index(current) + 1:
        raise ValueError("a step was skipped")


def open_workspace() -> list[str]:
    return ["MAP", "WALK"]


def reviewers(kinds: list[str]) -> list[str]:
    table = json.loads(RIPPLE.read_text())
    found = []
    for kind in kinds:
        if kind not in table:
            raise KeyError(kind)
        for council in table[kind]:
            if council not in found:
                found.append(council)
    return found


def require_lookup(kinds: list[str], chosen: list[str]) -> None:
    if chosen != reviewers(kinds):
        raise ValueError("reviewers come from ripple.json")


def specialist_is_session(name: str) -> bool:
    return name in set(COUNCILS) or name in HANDS


def review_covers(matched: list[str], reviewed: list[str]) -> None:
    missing = [name for name in matched if name not in reviewed]
    if missing:
        raise ValueError("a matched specialist is missing from the review")


def sign_off(verdict: str, reason: str) -> None:
    if verdict not in {"pass", "fail", "stop", "not_applicable"}:
        raise ValueError(verdict)
    if verdict == "not_applicable" and len(reason.split()) < 10:
        raise ValueError("a not_applicable reason needs 10 words")


def rubber_stamp(verdicts: list[str]) -> bool:
    last = verdicts[-20:]
    return len(last) == 20 and all(item == "not_applicable" for item in last)


def overrule(subject: str, evidence: str) -> None:
    if subject != "priority" and not evidence:
        raise PermissionError("Andy overrules only on priority or with auditor evidence")


def gap_report(ways: list[str], picked: str, owner_step: str) -> dict:
    if len(ways) != 2 or picked not in ways or not owner_step:
        raise ValueError("a gap names two ways, the pick, and one Owner step")
    return {"ways": list(ways), "picked": picked, "owner_step": owner_step}


def clear_stop(by: str, *, fixed: bool = False, owner_overrule: bool = False) -> None:
    if by == "continue" and not fixed and not owner_overrule:
        raise PermissionError("Andy's continue does not clear a stop")
    if not fixed and not owner_overrule:
        raise PermissionError("an open stop blocks the merge")
