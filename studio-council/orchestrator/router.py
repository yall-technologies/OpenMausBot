"""Pick a hands model. The chairman and qwen3-8b are never hands."""

import math

from orchestrator.cloud_seats import GROUNDING_MODEL, MODELS, chair_model

LOCAL = "gpt-oss-120b"
VISION = "ornith-1.5-122b"


def cautious(passed: int, n: int) -> float:
    if n <= 0:
        return 0.0
    z = 1.64
    p = passed / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return centre - margin


def pick(cell: list[dict], *, risk: str, needs_vision: bool, cloud_up: set[str], council: str, offline: bool, index: int) -> dict:
    if needs_vision:
        return {"model": VISION, "rule": "bar"}
    chair = chair_model(council)
    if offline:
        return {"model": LOCAL, "rule": "offline"}
    ranked = []
    for row in cell:
        if row["model"] in {chair, GROUNDING_MODEL}:
            continue
        ranked.append((cautious(row["passed"], row["n"]), row["model"], row["model"] in cloud_up))
    ranked.sort(key=lambda row: row[0], reverse=True)
    up = [row for row in ranked if row[2]]
    if not up:
        return {"model": LOCAL, "rule": "failover"}
    if ranked and not ranked[0][2]:
        return {"model": up[0][1], "rule": "capacity"}
    choice = 1 if risk == "low" and len(up) > 1 and index % 10 == 0 else 0
    return {"model": up[choice][1], "rule": "explore" if choice else "bar"}


def heal_model(ladder: list[str], level: int, attempt: int) -> str:
    if attempt <= 1:
        return ladder[level]
    return ladder[min(level + 1, len(ladder) - 1)]
