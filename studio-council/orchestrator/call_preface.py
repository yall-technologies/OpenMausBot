"""Every model call starts with the Owner card and then the conduct card."""

from orchestrator.conduct import card as conduct_card


def preface(owner_card: str, body: str) -> str:
    conduct = conduct_card()
    if not owner_card.strip():
        raise ValueError("a call needs the Owner card")
    return f"{owner_card.rstrip()}\n{conduct}\n{body}"


def starts_with_both(text: str, owner_card: str) -> bool:
    conduct = conduct_card()
    return text.startswith(f"{owner_card.rstrip()}\n{conduct}\n")
