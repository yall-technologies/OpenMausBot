"""Build the Owner card from core ledger rows. Every line ends in its ledger id."""

from pathlib import Path

SECTIONS = (
    ("building", "What we are building and why"),
    ("models", "The model order"),
    ("principle", "The principles"),
    ("stack", "The stack"),
    ("voice", "How he talks"),
)
LIMIT = 400


def render(rows: list[dict]) -> str:
    lines = []
    for key, title in SECTIONS:
        for row in rows:
            if not row.get("core"):
                continue
            if str(row.get("topic", "")).split(".", 1)[0] != key:
                continue
            lines.append(f"{title}: {row['statement']} ({row['id']})")
    text = "\n".join(lines)
    if len(text.split()) > LIMIT:
        raise ValueError("card over 400 tokens")
    return text


def write_card(path: Path, rows: list[dict]) -> str:
    text = render(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + ("\n" if text else ""))
    return text


def lead(card: str, items: list) -> list:
    if not card.strip():
        raise ValueError("the card is entry 0")
    return [card, *items]


def usable(rows: list[dict]) -> list[dict]:
    return [row for row in rows if not row.get("valid_to")]
