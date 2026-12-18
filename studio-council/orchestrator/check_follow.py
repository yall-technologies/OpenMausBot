"""A check that fails good work twice becomes a root-cause row."""

from orchestrator.db.root_cause_io import insert_cause


def note_false_failures(conn, check_id: str, times: int, now: str) -> str | None:
    if times < 2:
        return None
    return insert_cause(
        conn, kind="check", failure_ref=f"false-{check_id}", workspace="studio", role="qa-release",
        tag="check", method="replay", evidence={
            "replay_ids": [check_id], "changed": check_id, "before": "pass", "after": "fail",
        }, now=now,
    )
