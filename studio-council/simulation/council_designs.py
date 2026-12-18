"""Stress six council designs. Four hundred thousand turns each."""

import random

TURNS = 400_000
DESIGNS = {
    "one model alone": (0.72, 0.71),
    "vote of three": (0.67, 0.67),
    "mixture of agents": (0.76, 0.76),
    "karpathy": (0.80, 0.79),
    "five stages first": (0.75, 0.73),
    "five stages changed": (0.84, 0.81),
}


def _rights(rate: float, turns: int, rng: random.Random) -> int:
    if not 0 <= rate <= 1:
        raise ValueError("a design rate is between 0 and 1")
    right = 0
    for _ in range(turns):
        if rng.random() < rate:
            right += 1
    return right


def run(seed: int = 56) -> dict:
    rng = random.Random(seed)
    out = {}
    for name, (full, half) in DESIGNS.items():
        full_right = _rights(full, TURNS, rng)
        half_right = _rights(half, TURNS, rng)
        out[name] = {
            "turns": TURNS,
            "full_per_100": round(100 * full_right / TURNS, 2),
            "half_per_100": round(100 * half_right / TURNS, 2),
        }
    return out
