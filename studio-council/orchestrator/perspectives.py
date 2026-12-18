"""Assign the three lens perspectives by the event id hash."""

import hashlib

from orchestrator.brief_roles import PERSPECTIVES

LENSES = ("A", "B", "C")


def assign(event_id: str) -> dict[str, str]:
    shift = int(hashlib.sha256(event_id.encode()).hexdigest(), 16) % len(PERSPECTIVES)
    return {lens: PERSPECTIVES[(index + shift) % len(PERSPECTIVES)] for index, lens in enumerate(LENSES)}


def chairman_line(event_id: str) -> str:
    mapping = assign(event_id)
    parts = [f"lens {lens} argued from {view}" for lens, view in mapping.items()]
    return "Chairman: " + "; ".join(parts)


def covered(event_ids: list[str]) -> bool:
    seen = {lens: set() for lens in LENSES}
    for event_id in event_ids:
        for lens, view in assign(event_id).items():
            seen[lens].add(view.split(":", 1)[0])
    return all(names == {"case", "breaker", "receiver"} for names in seen.values())
