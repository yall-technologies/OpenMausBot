"""Owner screens stay large, one action to a card, and free of config keys and jargon."""

import re
from pathlib import Path

GLOSSARY = Path(__file__).resolve().parents[1] / "control" / "glossary.ts"


def jargon_words() -> list[str]:
    text = GLOSSARY.read_text()
    listed = re.search(r"export const jargon = \[([^\]]*)\]", text)
    if not listed:
        return []
    return re.findall(r'"([^"]+)"', listed.group(1))


def grade(text: str) -> list[str]:
    problems = []
    for match in re.finditer(r"font-size:\s*(\d+)px", text):
        if int(match.group(1)) < 20:
            problems.append(f"{match.group(1)} px text")
            break
    cards = re.findall(r"<article\b[\s\S]*?</article>", text)
    if any(card.count("<button") > 1 for card in cards):
        problems.append("two actions")
    if re.search(r"\b[A-Z][A-Z0-9]+_KEY\b", text):
        problems.append("config key")
    for match in re.finditer(r"height:\s*(\d+)px", text):
        if int(match.group(1)) < 56:
            problems.append("button shorter than 56 px")
            break
    for label in re.findall(r"<button[^>]*>([^<]+)</button>", text):
        words = label.lower().split()
        if not any(word in {"pause", "audit", "open", "save", "turn", "confirm", "ship"} for word in words):
            problems.append("button has no verb")
            break
    for sentence in re.findall(r"<p>([^<]+)</p>", text):
        if len(sentence.split()) > 12:
            problems.append("sentence over 12 words")
            break
    if 'data-taps="2"' in text and "spoken" not in text:
        problems.append("needs more than one tap")
    for word in jargon_words():
        if re.search(rf"\b{re.escape(word)}\b", text):
            problems.append(f"jargon {word}")
    return problems
