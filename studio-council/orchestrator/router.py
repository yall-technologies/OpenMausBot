"""Pick a hands model. The chairman and qwen3-8b are never hands."""

import json
import math

from orchestrator.cloud_seats import GROUNDING_MODEL, MODELS, chair_model
from orchestrator.db.ids import new_id
from orchestrator.db.insert_route_log import insert_route_log
from orchestrator.cloud_seats import MODELS, chair_model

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
        return {"model": VISION, "rule": "failover"}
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


def opening_level(risk: str, ladder_length: int) -> int:
    if ladder_length < 1:
        raise ValueError("a ladder needs a model")
    return 0 if risk == "high" else ladder_length - 1


def heal_model(ladder: list[str], level: int, attempt: int) -> str:
    """Ladder index 0 is the top. Heal 1 stays. Heal 2 moves one step toward the top."""
    if level < 0 or level >= len(ladder):
        raise ValueError("level is off the ladder")
    if attempt >= 2:
        level = max(0, level - 1)
    return ladder[level]


def move_level(current: int, proposed: int) -> int:
    if proposed > current:
        raise ValueError("an item does not move down")
    return proposed


def record_choice(conn, event_id: str, decided_at: str, started_at: str, candidates: list, picked: str, rule: str, level: int) -> None:
    if decided_at >= started_at:
        raise ValueError("the route log is written before the job starts")
    insert_route_log(conn, new_id(), event_id, decided_at, json.dumps(candidates), picked, rule, level)


def hands_candidates(council: str) -> list[str]:
    chair = chair_model(council)
    return [model for model in MODELS if model != chair]
