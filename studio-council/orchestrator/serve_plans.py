"""Run the planner and store the forecast."""

from orchestrator.db.forecast_io import insert_forecast
from orchestrator.db.tx import transaction
from orchestrator.planner.backward import on_time
from orchestrator.planner.critical_path import critical_path
from orchestrator.planner.options import options_for
from orchestrator.planner.simulate import finish_times, percentile, summarize


def simulate(conn, payload: dict) -> dict:
    tasks = payload.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks are required")
    for task in tasks:
        if not task.get("id") or "p50" not in task or "p90" not in task:
            raise ValueError("each task needs id, p50 and p90")
        if float(task["p90"]) < float(task["p50"]):
            raise ValueError(f"{task['id']} p90 is below p50")
        task.setdefault("deps", [])
    runs = int(payload.get("runs") or 1000)
    if runs < 1 or runs > 5000:
        raise ValueError("runs must be from 1 to 5000")
    lanes = int(payload.get("lanes") or 1)
    if lanes < 1 or lanes > 3:
        raise ValueError("lanes must be from 1 to 3")
    seed = int(payload.get("seed") or 0)
    samples = finish_times(tasks, runs, seed, lanes)
    summary = summarize(samples)
    path = critical_path(tasks)
    deadline = payload.get("deadline")
    if deadline is None:
        deadline = percentile(samples, 0.40)
    deadline = float(deadline)
    probability = on_time(samples, deadline)
    choices = options_for(tasks, samples, deadline, seed, lanes) if probability < 0.80 else []
    workspace = str(payload.get("workspace") or "studio")
    with transaction(conn):
        insert_forecast(conn, workspace, summary, path, deadline, probability, choices, "2026-12-18T00:00:00Z")
    return {
        "p50": summary["p50"],
        "p80": summary["p80"],
        "p90": summary["p90"],
        "critical_path": path,
        "deadline": deadline,
        "on_time_probability": probability,
        "options": choices,
    }
