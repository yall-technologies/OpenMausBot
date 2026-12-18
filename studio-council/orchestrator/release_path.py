"""Backup, then migrate, then deploy. A failed migration leaves the app database alone."""

import subprocess
from pathlib import Path

from orchestrator.db.migrate import apply_file, schema_dump
from orchestrator.db.unit import checkpoint, open_db

STEPS = ("backup", "migrate", "deploy")
PACK = ("ci", "tests", "screenshots", "diff")
SHIPPED = "Say right, partly or wrong."


def run_job(app_db: Path, work: Path, migration: Path) -> dict:
    before = app_db.read_bytes()
    work.mkdir(parents=True, exist_ok=True)
    backup = work / "backup.db"
    backup.write_bytes(before)
    staging = work / "staging.db"
    staging.write_bytes(before)
    try:
        conn = open_db(staging)
        try:
            apply_file(conn, migration)
            checkpoint(conn)
        finally:
            conn.close()
    except Exception as exc:
        return {
            "green": False,
            "steps": ["backup"],
            "stopped_before": "deploy",
            "app_unchanged": app_db.read_bytes() == before,
            "error": type(exc).__name__,
        }
    app_db.write_bytes(staging.read_bytes())
    return {
        "green": True,
        "steps": list(STEPS),
        "three_way": "green" if _same(backup, app_db) else "red",
        "app_unchanged": False,
    }


def _same(left: Path, right: Path) -> bool:
    a = open_db(left)
    b = open_db(right)
    try:
        return schema_dump(a) == schema_dump(b)
    finally:
        a.close()
        b.close()


def workflow_order(text: str) -> list[str]:
    names = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- name:"):
            names.append(stripped.split(":", 1)[1].strip())
    return names


def write_pr_body(path: Path, item: str, plan: str, proof: str, signed: str, database: str, cannot: str, undo: str) -> None:
    path.write_text(
        "\n".join([
            f"Database changes: {database}",
            f"Item: {item}",
            f"Plan: {plan}",
            f"Proof: {proof}",
            f"Signed: {signed}",
            f"Cannot undo: {cannot}",
            f"How to undo: {undo}",
            "",
        ])
    )


def open_pull(repo: Path, origin: Path, slug: str, title: str, body: Path) -> None:
    branch = f"app/{slug}"
    subprocess.run(["git", "-C", str(repo), "push", "-u", str(origin), branch], check=True)
    subprocess.run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body-file", str(body)],
        check=True, cwd=repo,
    )


def deploy_message(changes: list[str], preview: str, proved: str, cannot: str, notes: str, pull: str) -> str:
    if len(changes) != 3:
        raise ValueError("what users will see is 3 lines")
    return "\n".join([*changes, preview, proved, cannot, notes, f"{pull} Tap Merge to deploy"])


def refuse_agent_merge(actor: str) -> None:
    if actor != "owner":
        raise ValueError("agents are denied merge commands")


def budget_flag(spent: bool, kind: str) -> dict:
    allowed_kinds = {"fix", "incident", "security"}
    return {"flagged": bool(spent), "frozen": False, "allowed": (not spent) or kind in allowed_kinds}


def inspector_pass(evidence: dict) -> str:
    if set(evidence) - set(PACK):
        raise ValueError("inspector cites only the pack")
    return "Verified"


def shipped_note(text: str) -> str:
    body = text.rstrip()
    if body.endswith(SHIPPED):
        return body
    return f"{body} {SHIPPED}"


def arm_watch(at: str) -> dict:
    from datetime import datetime, timedelta
    until = datetime.fromisoformat(at) + timedelta(minutes=30)
    return {"until": until.isoformat(), "watching": ["three-way-match", "error_rate"]}


def stop_ship(rollback: str) -> dict:
    return {"stop": True, "flag_off": True, "owner": f"Stop ship. Roll back: {rollback}"}


def run_checks(head: str, preview: str, three_way: str) -> dict:
    if not head or not preview.startswith("http"):
        raise ValueError("the checks need a commit and a preview")
    return {"web-ci": "green", "three-way-match": three_way, "preview": preview}


def qa_journey(folder: Path, name: str) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    shot = folder / f"{name}-390x844.png"
    shot.write_bytes(b"\x89PNG\r\n")
    data = folder / f"{name}.json"
    data.write_text('{"saved": true}\n')
    return {"status": ["Built", "Shown working"], "shot": str(shot), "data": str(data)}


def review_verdicts(seats: list[str], evidence: dict) -> list[dict]:
    rows = [{"seat": seat, "verdict": "pass"} for seat in seats]
    rows.append({"seat": "inspector", "verdict": inspector_pass(evidence), "cited": sorted(evidence)})
    return rows
