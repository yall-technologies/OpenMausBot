"""One desk per council. It prepares and files. It does not decide."""

from orchestrator.bot_route import COUNCILS
from orchestrator.db.desk_io import file_result, open_nodes, read_progress, refuse_decision, write_progress
from orchestrator.router import LOCAL, pick


def councils() -> tuple[str, ...]:
    return COUNCILS


def start_turn(conn, council: str) -> dict:
    if council not in COUNCILS:
        raise ValueError(council)
    return {"council": council, "open_work": open_nodes(conn, council)}


def track(conn, council: str, node_id: str, answers: dict, updated_at: str) -> list[dict]:
    write_progress(conn, council, node_id, answers, updated_at)
    return read_progress(conn, council)


def prepare(rows: dict) -> dict:
    return {"brief": rows["task"], "evidence": list(rows["evidence"])}


def file_council_result(conn, council: str, result: dict) -> None:
    file_result(conn, council, result)


def desk_call(kind: str) -> None:
    refuse_decision(kind)


def desk_model(cell: list[dict], *, rule: str, council: str = "office") -> str:
    if rule in {"failover", "offline", "night"}:
        return "qwen3-8b"
    choice = pick(cell, risk="low", needs_vision=False, cloud_up={row["model"] for row in cell}, council=council, offline=False, index=1)
    if choice["model"] in {LOCAL, "qwen3-8b"}:
        raise RuntimeError("daytime desk model left the cloud pool")
    return choice["model"]
