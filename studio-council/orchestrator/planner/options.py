"""Options when the deadline is tighter than the forecast."""

from orchestrator.planner.backward import on_time
from orchestrator.planner.simulate import finish_times, summarize


def options_for(tasks: list[dict], samples: list[float], deadline: float, seed: int, lanes: int) -> list[dict]:
    base = on_time(samples, deadline)
    found = []
    summary = summarize(samples)
    moved = on_time(samples, summary["p80"])
    if moved > base:
        found.append({"name": "move the date to the P80 finish", "on_time_probability": moved})
    reused = []
    for task in tasks:
        copy = dict(task)
        if task["id"] == "F":
            copy["p50"] = max(1.0, task["p50"] / 3)
            copy["p90"] = max(copy["p50"] + 1, task["p90"] / 3)
        reused.append(copy)
    reuse_samples = finish_times(reused, len(samples), seed, lanes)
    reuse_prob = on_time(reuse_samples, deadline)
    if reuse_prob > base:
        found.append({"name": "swap the long build for a reuse hit", "on_time_probability": reuse_prob})
    if lanes < 3:
        wider = finish_times(tasks, len(samples), seed, lanes + 1)
        wider_prob = on_time(wider, deadline)
        if wider_prob > base:
            found.append({"name": "add a parallel lane", "on_time_probability": wider_prob})
    return found
