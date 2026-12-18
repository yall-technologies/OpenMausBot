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


def check(reply: str, owner_words: str, answered: list[str], failures: int, matches: list[str], looked: str) -> dict:
    if failures >= 2:
        return {"ok": False, "fallback": fallback(matches, looked)}
    lower = reply.lower()
    if any(phrase in lower for phrase in PHRASES) and not matches:
        return {"ok": False, "reason": "made-up"}
    if lower.strip() in {"i'm not sure", "im not sure"}:
        return {"ok": False, "reason": "bare-doubt"}
    if any(question.lower() in lower for question in answered):
        return {"ok": False, "reason": "already-answered"}
    reply_words = set(reply.lower().split())
    owner = set(owner_words.lower().split())
    if reply_words and len(reply_words & owner) / len(reply_words) > 0.6 and "?" not in reply:
        return {"ok": False, "reason": "echo"}
    return {"ok": True}


def fallback(matches: list[str], looked: str) -> str:
    if matches:
        return "Do you mean " + " or ".join(matches) + "?"
    return f"I looked in {looked} and found nothing called that. Is it a new idea, or does it go by another name?"
