"""One card of business questions. Technical questions are refused. Answered ones are skipped."""

import re

PROMPTS = (
    ("who", "Who is it for?", ("who it is for", "who")),
    ("day_one", "What must it do on day one?", ("day one", "what it must do")),
    ("never", "What must it never do?", ("never", "what it must never do")),
    ("paid", "Is it paid or free?", ("paid or free", "paid")),
    ("example", "Give one real example of someone using it.", ("example", "real example")),
)
DEFAULTS = {
    "who": "the Owner",
    "day_one": "one working page",
    "never": "an agent does not deploy",
    "paid": "free",
    "example": "the Owner tries the page once",
}
TECHNICAL = (
    "database", "schema", "api", "endpoint", "react", "sql", "index",
    "migration", "typescript", "server", "function", "component",
)


def profile_map(text: str) -> dict[str, str]:
    found = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        found[key.strip().lower()] = value.strip()
    return found


def is_technical(question: str) -> bool:
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    return any(word in words for word in TECHNICAL)


def business_card(profile_text: str) -> dict:
    known = profile_map(profile_text)
    questions = []
    defaults = {}
    for key, prompt, aliases in PROMPTS:
        answer = next((known[alias] for alias in aliases if alias in known), None)
        defaults[key] = answer or DEFAULTS[key]
        if answer:
            continue
        questions.append({"key": key, "prompt": prompt})
    return {"questions": questions[:5], "defaults": defaults}


def card_body(card: dict) -> str:
    lines = [row["prompt"] for row in card["questions"]]
    return "\n".join(lines)
