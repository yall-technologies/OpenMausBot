"""Race file and long-lead queue. A due card jumps the queue even when its stage is not live."""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

REQUIRED_RACE = ("goal", "date", "set_by", "price_per_year", "done_checks")
ACCOUNTS = ("uptime", "errors", "mail sender", "payments", "accounting", "support inbox", "vault")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def race_errors(doc: dict) -> list[str]:
    return [key for key in REQUIRED_RACE if key not in doc or doc[key] in ("", None, [], {})]


def card_errors(cards: list[dict]) -> list[str]:
    errors = []
    for card in cards:
        if "lead_days" not in card or "needed_by" not in card:
            errors.append(card.get("name", "card"))
    return errors


def send_on(card: dict) -> date:
    needed = datetime.strptime(card["needed_by"], "%Y-%m-%d").date()
    return needed - timedelta(days=int(card["lead_days"]) + 7)


def queue(cards: list[dict], today: date) -> list[dict]:
    def rank(card: dict) -> tuple:
        due = send_on(card) <= today
        return (0 if due else 1, send_on(card).isoformat())

    return sorted(cards, key=rank)


def account_lines(text: str) -> dict[str, str]:
    found = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        name, status = line.split(":", 1)
        found[name.strip()] = status.strip()
    return found


def missing_accounts(text: str) -> list[str]:
    found = account_lines(text)
    return [name for name in ACCOUNTS if found.get(name) not in ("present", "absent")]
