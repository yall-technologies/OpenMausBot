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
    if fact == "named_parked":
        return "Intend to park the named item. Say pull to bring it in."
    return f"Intend to handle {fact.replace('_', ' ')}."


def heads_up(assumed: str, parked: str) -> str | None:
    parts = [part for part in (assumed, parked) if part]
    if not parts:
        return None
    return "Heads-up: " + "; ".join(parts)


def small_slice(fact: str) -> dict:
    return {"gear": 2, "line": line_for(fact), "slice": "the smallest change that separates the two readings"}


def may_ask(*, in_sources: bool, only_owner: bool, different_builds: bool, first_look_settles: bool) -> None:
    if in_sources or not only_owner or not different_builds or first_look_settles:
        raise ValueError("a question is blocked")


def phone_started(pieces: list[str]) -> str:
    return started_line(pieces)


def started_line(pieces: list[str]) -> str:
    if len(pieces) < 2:
        raise ValueError("a started line needs two pieces")
    building = sum(1 for piece in pieces if piece == "building")
    parked = sum(1 for piece in pieces if piece == "parked")
    rules = sum(1 for piece in pieces if piece == "rule")
    return f"Started {len(pieces)}: {building} building, {parked} parked, {rules} rule saved."


def widest(defaults: list[dict]) -> list[dict]:
    ranked = sorted(defaults, key=lambda row: row["reach"], reverse=True)
    shown = []
    for row in ranked:
        if not row["undoable"]:
            shown.append(dict(row, gear=3))
        else:
            shown.append(dict(row))
        if len(shown) == 3:
            break
    return shown


def apply_no(pieces: list[str], index: int, replacement: str) -> list[str]:
    changed = list(pieces)
    changed[index - 1] = replacement
    return changed


def bind_negative(claims: list[str]) -> str:
    return claims[-3:][0] if len(claims) >= 3 else claims[-1]


def trust(wrongs: int) -> int:
    return 2 if wrongs >= 2 else 1
