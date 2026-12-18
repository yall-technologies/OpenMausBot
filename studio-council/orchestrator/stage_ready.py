"""One job: name the first missing layer before a stage is raised."""

from orchestrator.db import stage_io

FIELDS = ("definition", "data_source", "update_rhythm", "owner", "range")


def first_gap(conn, specialist: str, metric: dict | None) -> str | None:
    if not stage_io.role(conn, specialist):
        return "role"
    if not stage_io.procedure(conn, specialist):
        return "procedure"
    if not metric or any(not metric.get(field) for field in FIELDS):
        return "metric"
    if not stage_io.loop_or_check(conn, specialist):
        return "loop"
    if not stage_io.source_connected(conn, specialist):
        return "data source"
    return None
