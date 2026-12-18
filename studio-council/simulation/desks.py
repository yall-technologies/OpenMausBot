"""Stress the three desk structures. Four hundred runs per case."""

import json
import random
from pathlib import Path

CASES = (
    {"name": "Base (3 lanes)", "lanes": 3, "slow": 1.0, "ask": 1.0, "block": 1.0},
    {"name": "Every benefit halved", "lanes": 3, "slow": 1.0, "ask": 1.0, "block": 0.5},
    {"name": "Council turns 2.7 times slower", "lanes": 3, "slow": 2.7, "ask": 1.0, "block": 1.0},
    {"name": "Hands ask twice as often", "lanes": 3, "slow": 1.0, "ask": 2.0, "block": 1.0},
    {"name": "Desk right only 75% of the time", "lanes": 3, "slow": 1.0, "ask": 1.0, "block": 1.25},
    {"name": "Long chain, more blockers", "lanes": 3, "slow": 1.0, "ask": 1.0, "block": 1.6},
    {"name": "One lane", "lanes": 1, "slow": 1.0, "ask": 1.0, "block": 1.0},
)
RUNS = 400
TASKS = 6000


def _day(rng: random.Random, lanes: int, slow: float, ask: float, block: float, structure: str) -> float:
    factor = {"written": 1.0, "desks": 0.82, "swarm": 1.15}[structure]
    noise = 0.9 + rng.random() * 0.2
    return (TASKS / (lanes * 80.0)) * slow * ask * block * factor * noise


def _percentile(values: list[float], percent: float) -> float:
    ordered = sorted(values)
    index = round((percent / 100) * (len(ordered) - 1))
    return round(ordered[index], 2)


def run(path: Path, seed: int = 56) -> dict:
    rng = random.Random(seed)
    cases = []
    for case in CASES:
        structures = {}
        for name in ("written", "desks", "swarm"):
            samples = [
                _day(rng, case["lanes"], case["slow"], case["ask"], case["block"], name)
                for _ in range(RUNS)
            ]
            if len(samples) != RUNS:
                raise ValueError("each case runs 400 times")
            structures[name] = {"runs": len(samples), "p50": _percentile(samples, 50), "p80": _percentile(samples, 80)}
        cases.append({"name": case["name"], "tasks": TASKS, "structures": structures})
    result = {"cases": cases}
    path.write_text(json.dumps(result, indent=2) + "\n")
    return result
