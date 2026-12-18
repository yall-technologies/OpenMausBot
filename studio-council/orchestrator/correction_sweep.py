"""One job: record one line that conflicts with a current ledger row."""

from pathlib import Path

from orchestrator.db import improve_io, mining_io
from orchestrator.db.ids import new_id
from orchestrator.fix_files import unified_diff


def receive(conn, studio: Path, ledger_id: str, source: str, line: str, now: str) -> str:
    case_id = "sweep" + new_id().replace("-", "")[:12]
    target = "control/prompts/corrections.txt"
    path = studio / target
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text() if path.is_file() else ""
    diff = unified_diff(target, old, old + line + "\n")
    diff_path = studio / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    case_file = f"evals/cases/proposed/{case_id}.yaml"
    (studio / case_file).parent.mkdir(parents=True, exist_ok=True)
    (studio / case_file).write_text(f"description: {case_id}\nvars:\n  input: '{{}}'\nassert:\n  - type: is-json\n")
    improve_io.insert_case(
        conn, case_id=case_id, born_from=ledger_id, role="office", file=case_file,
        sha256=case_id, held_out=0, now=now,
    )
    improve_io.insert_improvement(conn, {
        "kind": "prompt", "target_path": target, "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id, "proposer": "office",
    })
    mining_io.insert_correction(conn, new_id(), ledger_id, 1, 0, case_id, None)
    return case_id
