"""Set the gear from facts. Gear 1 and 2 never ask a question."""

FACTS = ("different_files", "replaces_ledger", "claim_false", "guessed_term", "named_parked")


def gear_for(outside: bool, two_way: bool) -> int:
    if outside:
        return 3
    if two_way:
        return 1
    return 2


def line_for(fact: str) -> str:
    if fact not in FACTS:
        raise ValueError(fact)
    return f"Intend to handle {fact.replace('_', ' ')}."


def apply_no(pieces: list[str], index: int, replacement: str) -> list[str]:
    changed = list(pieces)
    changed[index - 1] = replacement
    return changed


def bind_negative(claims: list[str]) -> str:
    return claims[-3:][0] if len(claims) >= 3 else claims[-1]


def trust(wrongs: int) -> int:
    return 2 if wrongs >= 2 else 1
