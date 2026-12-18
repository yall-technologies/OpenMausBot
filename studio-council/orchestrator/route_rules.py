"""Router bars, pools, and the escalation ladder. Seats stay as they are."""

import json
from pathlib import Path

from orchestrator.cloud_seats import GROUNDING_MODEL, MODELS, chair_model
from orchestrator.router import LOCAL, cautious, heal_model, opening_level, pick

BARS = {"low": 0.60, "medium": 0.75, "high": 0.85}
ROUTED = ("work_order", "research", "loop", "night", "replay", "picture", "escalation")
NEVER = ("decision", "plan", "review", "priority", "deploy", "inspector")
MODELS_FILE = Path(__file__).resolve().parents[1] / "control" / "models.json"
KINDS = (
    "ui_component", "page", "api_route", "db_migration", "policy", "test_writing", "bug_fix",
    "refactor", "research", "copy", "data_report", "vision_check", "chore", "idea",
)


def pools() -> dict[str, str]:
    rows = json.loads(MODELS_FILE.read_text())["models"]
    found = {row["id"]: row["pool"] for row in rows}
    if any(pool not in {"cloud", "local"} for pool in found.values()):
        raise ValueError("a model pool is cloud or local")
    return found


def default_model() -> str:
    return json.loads(MODELS_FILE.read_text())["default"]


def hands_candidates(council: str, cloud_up: set[str], *, offline: bool = False, night: bool = False, memory_ok: dict | None = None) -> list[str]:
    chair = chair_model(council)
    names = []
    for model, pool in pools().items():
        if model in {chair, GROUNDING_MODEL}:
            continue
        if memory_ok is not None and not memory_ok.get(model, False):
            continue
        if pool == "local" and not (offline or night or not cloud_up):
            continue
        if pool == "cloud" and model not in cloud_up:
            continue
        names.append(model)
    return names


def local_pick(*, offline: bool = False, night: bool = False, cloud_up: set[str] | None = None) -> dict:
    if night:
        return {"model": LOCAL, "rule": "night"}
    if offline:
        return {"model": LOCAL, "rule": "offline"}
    if not cloud_up:
        return {"model": LOCAL, "rule": "failover"}
    raise ValueError("local is only for failover, offline, or night")


def qualify(rows: list[dict], risk: str) -> list[dict]:
    scored = [dict(row, score=cautious(row["passed"], row["n"])) for row in rows]
    bar = BARS[risk]
    met = [row for row in scored if row["score"] >= bar]
    return met or scored


def choose(rows: list[dict], risk: str) -> dict:
    pool = qualify(rows, risk)
    best = max(row["score"] for row in pool)
    near = [row for row in pool if best - row["score"] <= 0.03]
    near.sort(key=lambda row: (row.get("cost", 0), row.get("seconds", 0), -row["score"]))
    return near[0]


def cell_model(exact: dict | None, any_size: dict | None, default: str) -> str:
    if exact and exact["n"] >= 5:
        return exact["model"]
    if any_size:
        return any_size["model"]
    if not default:
        raise ValueError("an empty cell has no default")
    return default


def ladder(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda row: cautious(row["passed"], row["n"]), reverse=True)


def start_index(pick_index: int, *, disagreed: bool = False, repeated: bool = False) -> int:
    if disagreed or repeated:
        return max(0, pick_index - 1)
    return pick_index


def after_fallbacks(level: int, times: int) -> int:
    if times >= 2:
        return max(0, level - 1)
    return level


def on_top_fail(level: int) -> str:
    if level == 0:
        return "andy"
    return "heal"


def plan_b(names: list[str]) -> str:
    return names[0]


def route_job(kind: str, cell: list[dict], council: str = "engineering") -> dict:
    if kind in NEVER or kind.startswith("council"):
        raise ValueError(f"{kind} is never routed")
    if kind not in ROUTED:
        raise ValueError(f"{kind} is never routed")
    cloud = set(MODELS)
    if kind == "picture":
        return pick(cell, risk="low", needs_vision=True, cloud_up=cloud, council=council, offline=False, index=1)
    if kind == "escalation":
        names = [row["model"] for row in ladder(cell)]
        return {"model": names[0], "rule": "escalated:top", "level": 0}
    return pick(cell, risk="low", needs_vision=False, cloud_up=cloud, council=council, offline=False, index=1)


def next_attempt(cell: list[dict], council: str, cloud_up: set[str]) -> dict:
    return pick(cell, risk="low", needs_vision=False, cloud_up=cloud_up, council=council, offline=False, index=1)


def rate_used(live_n: int, live_rate: float, bake_rate: float) -> float:
    if live_n >= 10:
        return live_rate
    return bake_rate


def tune(router_rate: float, best_rate: float, pinned: bool) -> dict:
    if best_rate - router_rate > 0.03:
        return {"pinned": True, "explore": 5}
    if pinned and router_rate >= best_rate:
        return {"pinned": False, "explore": 10}
    return {"pinned": pinned, "explore": 5 if pinned else 10}


def enabled(config: dict | None = None) -> bool:
    return True


def change_setting(conn, path: str) -> None:
    from orchestrator.db.improve_io import has_target
    if path not in {"control/router_bars.json", "control/models.json"}:
        raise ValueError("only bars, the explore rate and the default go through the fix path")
    if not has_target(conn, path):
        raise ValueError("a direct edit is refused outside the fix path")


def report_line(jobs: int, local: int, escalations: int, versus: str) -> str:
    return f"12 ROUTING {jobs} / {local} / {escalations} / {versus}"


def high_open(risk: str, length: int) -> int:
    return opening_level(risk, length)


def heal_step(names: list[str], level: int, attempt: int) -> str:
    return heal_model(names, level, attempt)
