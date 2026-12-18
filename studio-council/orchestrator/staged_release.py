"""A release walks family, then a small share, then everyone. A bad probe rolls it back."""

from orchestrator.db.release_store import log_release

STAGES = ("family", "small", "everyone")


def run_release(conn, bad_stage: str | None, at: str) -> dict:
    reached = []
    for stage in STAGES:
        if bad_stage == stage:
            log_release(conn, "rolled_back", 1, at)
            return {"final": "rolled_back", "reached": reached + [stage]}
        log_release(conn, stage, 0, at)
        reached.append(stage)
    return {"final": "everyone", "reached": reached}
