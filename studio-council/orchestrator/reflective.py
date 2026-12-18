"""One job: propose a prompt from a role's failed cases, never opening a held-out case."""

from pathlib import Path

from orchestrator.db import improve_io, mining_io
from orchestrator.fix_files import unified_diff


def failing_ids(conn) -> set[str]:
    found = set()
    for row in improve_io.output_paths(conn):
        path = Path(row["output_path"])
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1] == "fail":
                found.add(parts[0])
    return found


def propose_for_role(conn, studio: Path, role: str, now: str) -> dict | None:
    failed = failing_ids(conn)
    cases = [row for row in improve_io.list_cases(conn) if row["role"] == role and row["id"] in failed]
    plain = [row for row in cases if row["held_out"] == 0]
    if len(plain) < 20:
        return None
    opened = []
    lines = []
    for row in plain:
        path = studio / row["file"]
        opened.append(str(path))
        if path.is_file():
            lines.extend(path.read_text().splitlines())
    prompt = "\n".join(line for line in lines if line.startswith("description:")) + "\n"
    target = f"control/prompts/optimised-{role}.txt"
    destination = studio / target
    destination.parent.mkdir(parents=True, exist_ok=True)
    old = destination.read_text() if destination.is_file() else ""
    diff = unified_diff(target, old, prompt)
    case_id = "opt" + role.replace("-", "")
    diff_path = studio / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    case_file = f"evals/cases/proposed/{case_id}.yaml"
    case_path = studio / case_file
    case_path.parent.mkdir(parents=True, exist_ok=True)
    if not case_path.is_file():
        case_path.write_text(f"description: {case_id}\nvars:\n  input: '{{}}'\nassert:\n  - type: is-json\n")
        improve_io.insert_case(
            conn, case_id=case_id, born_from="reflective", role=role, file=case_file,
            sha256=case_id, held_out=0, now=now,
        )
    if improve_io.case_by_id(conn, case_id) is None or mining_io.has_improvement(conn, case_id):
        return None
    improvement = improve_io.insert_improvement(conn, {
        "kind": "prompt", "target_path": target, "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id, "proposer": "night",
    })
    mining_io.insert_taxonomy(conn, f"prompt-{role}", "reflective proposal", now, prompt[:80])
    return {"id": improvement, "opened": opened, "prompt": prompt}
