"""One thousand earliest-start runs. Durations are log-normal on P50 and P90."""

import math
import random


def draw(p50: float, p90: float, rng: random.Random) -> float:
    mu = math.log(p50)
    sigma = (math.log(p90) - math.log(p50)) / 1.2816
    return math.exp(mu + sigma * rng.gauss(0, 1))


def _order(tasks: list[dict]) -> list[str]:
    pending = {task["id"]: set(task["deps"]) for task in tasks}
    done = []
    while pending:
        ready = sorted(tid for tid, deps in pending.items() if not deps)
        if not ready:
            raise ValueError("cycle")
        tid = ready[0]
        done.append(tid)
        del pending[tid]
        for deps in pending.values():
            deps.discard(tid)
    return done


def finish_times(tasks: list[dict], runs: int, seed: int, lanes: int) -> list[float]:
    by_id = {task["id"]: task for task in tasks}
    order = _order(tasks)
    samples = []
    rng = random.Random(seed)
    for _ in range(runs):
        duration = {task["id"]: draw(task["p50"], task["p90"], rng) for task in tasks}
        ended = {}
        lane_free = [0.0] * lanes
        for tid in order:
            ready = max((ended[dep] for dep in by_id[tid]["deps"]), default=0.0)
            lane = min(range(lanes), key=lambda index: lane_free[index])
            start = max(ready, lane_free[lane])
            end = start + duration[tid]
            lane_free[lane] = end
            ended[tid] = end
        samples.append(max(ended.values()))
    return samples


def percentile(samples: list[float], fraction: float) -> float:
    ordered = sorted(samples)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def summarize(samples: list[float]) -> dict[str, float]:
    return {
        "p50": percentile(samples, 0.50),
        "p80": percentile(samples, 0.80),
        "p90": percentile(samples, 0.90),
    }
