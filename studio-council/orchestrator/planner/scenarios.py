"""Firing a signal wakes one branch and parks the path it replaces."""

from orchestrator.db.scenario_io import fire_signal, insert_scenario, mark_rehearsed, set_state
from orchestrator.db.tx import transaction


def add_scenario(conn, node_id: str, event: str, signal_id: str, branch_root: str, source: str = "premortem") -> str:
    with transaction(conn):
        return insert_scenario(conn, node_id, event, signal_id, 0.2, 30, branch_root, source)


def rehearse(conn, scenario_id: str, at: str) -> None:
    with transaction(conn):
        mark_rehearsed(conn, scenario_id, at)


def wake(conn, signal_id: str, woken: str, parked: str, at: str = "2026-12-18T00:00:00Z") -> dict:
    with transaction(conn):
        fire_signal(conn, signal_id, woken, parked, at)
        set_state(conn, woken, "pending")
        set_state(conn, parked, "parked")
    return {"messages": 0, "woken": woken, "parked": parked}
