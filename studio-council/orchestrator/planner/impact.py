"""Rank an ability by how many ideas it unblocks."""

from orchestrator.db.ripple_io import abilities, ideas_for, load_link
from orchestrator.db.tx import transaction


class ImpactError(ValueError):
    """The call did not name who waits."""


def load_csv(conn, text: str) -> int:
    added = 0
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("ability")]
    with transaction(conn):
        for line in lines:
            ability, idea = [part.strip() for part in line.split(",")]
            if load_link(conn, ability, idea):
                added += 1
    return added


def rank(conn) -> list[dict]:
    rows = []
    for ability in abilities(conn):
        ideas = ideas_for(conn, ability)
        rows.append({"ability": ability, "ideas": ideas, "score": len(ideas)})
    return sorted(rows, key=lambda row: row["score"], reverse=True)


def decide(text: str, waits: str, on_date: str) -> dict:
    if "who waits" not in text.lower():
        raise ImpactError("who waits")
    if not waits or not on_date:
        raise ImpactError("who waits")
    return {"who_waits": waits, "date": on_date, "text": text}
