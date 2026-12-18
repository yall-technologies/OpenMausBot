"""One job: write a probe or a heartbeat when its interval has elapsed."""

from datetime import datetime


def elapsed(last: str, now: str) -> float:
    start = datetime.strptime(last, "%Y-%m-%d %H:%M:%S")
    end = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    return (end - start).total_seconds() / 60


def due(last: str, now: str, minutes: float) -> bool:
    return elapsed(last, now) >= minutes
