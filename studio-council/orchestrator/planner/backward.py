"""Deadline slack and the share of runs that finish on time."""


def on_time(samples: list[float], deadline: float) -> float:
    if not samples:
        return 0.0
    return sum(1 for sample in samples if sample <= deadline) / len(samples)


def slack(earliest: float, latest: float) -> float:
    return latest - earliest
