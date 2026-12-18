"""Business questions for a new idea: build the card, send it as one message, start on the defaults.
Technical questions are refused and answered ones are skipped."""

import re
from datetime import datetime, timedelta

from orchestrator.db import intake_io

BUSINESS = (
    "who it is for",
    "what it must do on day one",
    "what it must never do",
    "paid or free",
    "one real example",
)
TECHNICAL = ("database", "schema", "api", "server", "migration")


def send(conn, questions: list[dict], profile: dict[str, str], sent_at: str) -> dict:
    if len(questions) > 5:
        raise ValueError("at most five questions")
    lines = []
    for question in questions:
        text = question["text"].strip().lower()
        if question.get("ask_whom") == "owner" and any(word in text for word in TECHNICAL):
            raise ValueError("a technical question addressed to the Owner is refused")
        if text not in BUSINESS:
            raise ValueError("questions are business questions")
        if text in profile:
            raise ValueError("a question the profile already answers is refused")
        default = question.get("default") or profile.get(text, "")
        if not default:
            raise ValueError("every question needs a default")
        lines.append(f"{text}: {default}")
    body = "\n".join(lines)
    intake_io.send_message(conn, "intake-" + sent_at, body, sent_at)
    return {"messages": intake_io.message_count(conn), "body": body, "started": True}


def answer(conn, question: str, text: str, asked_at: str, answered_at: str, profile_path) -> str:
    asked = datetime.strptime(asked_at, "%Y-%m-%d %H:%M:%S")
    answered = datetime.strptime(answered_at, "%Y-%m-%d %H:%M:%S")
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    with profile_path.open("a") as handle:
        handle.write(f"{question}: {text}\n")
    if question == "one real example":
        intake_io.save_example(conn, "example-" + answered_at, "owner example", text)
    if answered - asked <= timedelta(minutes=30):
        intake_io.insert_plan(conn, "replan-" + answered_at, answered_at)
        return "replan"
    intake_io.insert_inbox(conn, "late-" + answered_at, text)
    return "inbox"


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
TECHNICAL_WORDS = (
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
    return any(word in words for word in TECHNICAL_WORDS)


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
