"""One job: turn one failed conduct check into a case and a root cause."""

from pathlib import Path

from orchestrator.db import improve_io
from orchestrator.db.conduct_io import event_counts, insert_event
from orchestrator.db.ids import new_id
from orchestrator.db.root_cause_io import insert_cause
from orchestrator.fix_files import unified_diff


def record(conn, studio: Path, e_code: str, bot: str, job: str, what_next: str, now: str) -> dict:
    event_id = new_id()
    insert_event(conn, event_id, e_code, bot, job, what_next)
    case_id = "conduct" + event_id.replace("-", "")[:12]
    target = "control/prompts/conduct.txt"
    diff = unified_diff(target, "", f"{e_code} {job}\n")
    diff_path = studio / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    case_file = f"evals/cases/proposed/{case_id}.yaml"
    (studio / case_file).parent.mkdir(parents=True, exist_ok=True)
    (studio / case_file).write_text(f"description: {case_id}\nvars:\n  input: '{{}}'\nassert:\n  - type: is-json\n")
    improve_io.insert_case(
        conn, case_id=case_id, born_from=event_id, role=bot, file=case_file,
        sha256=case_id, held_out=0, now=now,
    )
    improvement = improve_io.insert_improvement(conn, {
        "kind": "process", "target_path": target, "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id, "proposer": "office",
    })
    cause = insert_cause(
        conn, kind="audit", failure_ref=event_id, workspace=None, role=bot, tag="process",
        method="rule", evidence={
            "replay_ids": [], "changed": e_code, "before": job, "after": what_next,
        }, now=now,
    )
    return {"event": event_id, "case": case_id, "improvement": improvement, "cause": cause, "rank": event_counts(conn)}
