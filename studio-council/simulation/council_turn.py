"""Stress the old whole-turn retry against a resume of the failed call."""

import random

TURNS = 200_000


def _survives(rng: random.Random, die: float, broken: float, tries: int, substitute: bool) -> bool:
    for _ in range(tries):
        roll = rng.random()
        if roll >= die + broken:
            return True
    if substitute and rng.random() >= die:
        return True
    return False


def _case(rng: random.Random, die: float, broken: float, tries: int, substitute: bool) -> dict:
    lost = 0
    for _ in range(TURNS):
        if not _survives(rng, die, broken, tries, substitute):
            lost += 1
    return {"turns": TURNS, "lost": lost, "lost_per_1000": round(1000 * lost / TURNS, 2)}


def run(seed: int = 56) -> dict:
    rng = random.Random(seed)
    cases = {}
    for name, die, broken in (
        ("base", 0.02, 0.08),
        ("json heavy", 0.02, 0.15),
    ):
        cases[name] = {
            "old": _case(rng, die, broken, 2, False),
            "new": _case(rng, die, broken, 3, True),
        }
    return cases
