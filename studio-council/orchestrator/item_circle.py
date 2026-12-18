"""Walk an item from the ask through review and the inspector's signature."""

import json
from pathlib import Path

from orchestrator.db import circle_io
from orchestrator.db.coverage_io import missing_count
from orchestrator.db.ids import new_id


def ask(conn, text: str, source: str, workspace: str) -> str:
    row_id = new_id()
    circle_io.insert_inbox(conn, row_id, text, source, workspace)
    return row_id


def write_plan(path: Path, plan: dict) -> dict:
    if not plan.get("changes") or not plan.get("ripple"):
        raise ValueError("plan schema")
    if plan.get("reuse") != "searched":
        raise ValueError("reuse search answered")
    if "forecast" not in plan or "cannot_undo" not in plan:
        raise ValueError("plan schema")
    if plan.get("auditor") != "qa-release":
        raise ValueError("step auditor")
    for milestone in plan["milestones"]:
        tests = milestone["tests"]
        if len(tests) < 3:
            raise ValueError("three tests per milestone")
        if not milestone.get("plan_b"):
            raise ValueError("a Plan B per milestone")
        if not all(test.get("seen_red") for test in tests):
            raise ValueError("every named test seen failing first")
    path.write_text(json.dumps(plan))
    return plan


def decide(conn, question: str, councils: list[str], positions: dict, chain: str, logged_at: str) -> None:
    missing = [council for council in councils if council not in positions]
    if missing:
        raise ValueError("every ripple council has a stored position")
    for council in councils:
        choice = positions[council]
        circle_io.insert_decision(conn, new_id(), question, council, json.dumps(choice), chain, choice["no"], logged_at)


def build_ready(conn, question: str, councils: list[str]) -> None:
    stored = circle_io.councils_stored(conn, question)
    if any(council not in stored for council in councils):
        raise ValueError("every ripple council has a stored position before BUILD starts")


def start_build(branch: str, workspace: Path, target: Path, *, jailed: bool) -> dict:
    if not jailed:
        raise PermissionError("jail")
    if branch == "main" or not branch.startswith("app/"):
        raise ValueError("branch name")
    home = workspace.resolve()
    place = target.resolve()
    if place != home and home not in place.parents:
        raise ValueError("workspace guard")
    return {"branch": branch, "jailed": True}


def review(conn, workspace: str, milestone: str, reviewer: str, worker: str, verdict: str, reasons: str, created_at: str) -> str:
    if reviewer == worker:
        raise ValueError("reviewer is not worker")
    if circle_io.open_incidents(conn):
        raise ValueError("no open stop")
    if not circle_io.objections_pass(conn, milestone):
        raise ValueError("every objection check passes")
    if missing_count(conn, workspace):
        raise PermissionError("v_coverage_missing is empty")
    row_id = new_id()
    circle_io.insert_review(conn, row_id, milestone, reviewer, worker, verdict, reasons, created_at)
    return row_id


def sign_audit(conn, milestone: str, signer: str, evidence: str, created_at: str) -> str:
    if signer != "inspector":
        raise PermissionError("signed row by the inspector identity only")
    if not evidence.strip():
        raise ValueError("a verdict comes from evidence only")
    row_id = new_id()
    circle_io.insert_review(conn, row_id, milestone, "inspector", "engineering", "pass", evidence, created_at)
    return row_id
