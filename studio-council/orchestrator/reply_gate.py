"""Code reply gate. Eight fixture outcomes, then a code-built fallback."""

import json
from pathlib import Path

PHRASES = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "past_claim_phrases.json").read_text())


def resolve(message: str, matches: list[str], looked: str) -> dict:
    if len(matches) == 1:
        return {"text": f"Fixed {matches[0]}.", "cites": [matches[0]], "question": None}
    if len(matches) > 1:
        return {"text": "Do you mean " + " or ".join(matches) + "?", "cites": [], "question": matches}
    return {"text": f"I looked in {looked}. Which one should I fix?", "cites": [], "question": looked}


def check(reply: str, owner_words: str, answered: list[str], failures: int, matches: list[str], looked: str, *, cited=None, known_ids=None, cites=None, action: bool = False, phrase: str = "that") -> dict:
    if failures >= 2:
        return {"ok": False, "fallback": fallback(matches, looked, phrase)}
    lower = reply.lower()
    if cited is not None and known_ids is not None and any(item not in known_ids for item in cited):
        return {"ok": False, "reason": "made-up"}
    if any(mark in lower for mark in PHRASES) and not matches and not cited:
        return {"ok": False, "reason": "made-up"}
    if lower.strip() in {"i'm not sure", "im not sure"}:
        return {"ok": False, "reason": "bare-doubt"}
    if any(question.lower() in lower for question in answered):
        return {"ok": False, "reason": "already-answered"}
    reply_words = set(reply.lower().split())
    owner = set(owner_words.lower().split())
    no_cite = not cites
    if reply_words and len(reply_words & owner) / len(reply_words) > 0.6 and "?" not in reply and no_cite and not action:
        return {"ok": False, "reason": "echo"}
    return {"ok": True}


def fallback(matches: list[str], looked: str, phrase: str = "that") -> str:
    if matches:
        return "Do you mean " + " or ".join(matches) + "?"
    return f"I looked in {looked} and found nothing called {phrase}. Is it a new idea, or does it go by another name?"


def screen_all(reply: str, *, ledger: list[dict], actions: list[dict], open_questions: list[dict], bound: str | None, thread: list[str], kind: str, subject: str, searched: list[str], folders: list[str], found: list[str], owner_words: str, answered: list[str], failures: int, matches: list[str], looked: str) -> dict:
    from orchestrator.not_found import judge as not_found
    from orchestrator.stale_gate import judge as stale
    base = check(reply, owner_words, answered, failures, matches, looked)
    if not base["ok"]:
        return base
    later = stale(reply, ledger=ledger, actions=actions, open_questions=open_questions, bound=bound, thread=thread)
    if not later["ok"]:
        return later
    folded = reply.lower()
    if "found nothing" in folded or "there's no" in folded or "there is no" in folded:
        missed = not_found(reply, kind=kind, subject=subject, searched=searched, folders=folders, ledger=found)
        if not missed["ok"]:
            return missed
    return base


def spoken_reply(text: str, packing: bool, owner_words: str, answered: list[str], failures: int, matches: list[str], looked: str) -> dict:
    if packing and text.strip().lower() == "looking that up":
        return {"ok": True, "narration": True}
    return check(text, owner_words, answered, failures, matches, looked)


def voice_call(pack_id: str | None, reply: str, owner_words: str) -> dict:
    from orchestrator.context_pack import allow_model_call
    allow_model_call(pack_id)
    return check(reply, owner_words, [], 0, [], "the pack")


PRAISE = ("great idea", "brilliant", "love this idea")


class GateError(ValueError):
    """The reply was sent back."""


def review(reply: dict) -> None:
    counter = str(reply.get("counter_case") or reply.get("strongest_objection") or "").strip()
    if not counter or counter.lower() in {"n/a", "none", "nothing"}:
        raise GateError("sent back: counter-case")
    previous = reply.get("previous_position")
    if previous and previous != reply.get("position") and not str(reply.get("new_evidence") or "").strip():
        raise GateError("sent back: named evidence")
    text = " ".join(str(reply.get(key) or "") for key in ("position", "counter_case", "strongest_objection"))
    if any(phrase in text.lower() for phrase in PRAISE):
        raise GateError("sent back: flattery")
