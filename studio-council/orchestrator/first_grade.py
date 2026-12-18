"""Owner screens stay large, one action to a card, and free of config keys."""

import re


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
    return problems
