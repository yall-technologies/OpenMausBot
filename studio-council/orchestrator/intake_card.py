"""One job: send up to five business questions as one message and start on the defaults."""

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
