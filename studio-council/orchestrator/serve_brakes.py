"""Persist brake results and escalation decisions."""

from pathlib import Path

from orchestrator.brakes import fresh, on_result
from orchestrator.db.brake_io import load_brake, save_brake
from orchestrator.db.escalation_io import owner_message_count
from orchestrator.db.procedure_io import insert_procedure, latest_procedure
from orchestrator.db.tx import transaction
from orchestrator.escalation import Council, decide
from orchestrator.paths import ROOT
from orchestrator.pause_all import claim, pause, resume
from orchestrator.playbooks import heal_brief, load_playbooks
from orchestrator.procedure_learn import learn

SEED = ROOT / "db" / "seeds" / "playbooks.csv"


def apply_brake(conn, payload: dict) -> dict:
    milestone = str(payload.get("milestone") or "").strip()
    workspace = str(payload.get("workspace") or "").strip()
    if not milestone or not workspace:
        raise ValueError("milestone and workspace are required")
    with transaction(conn):
        state = load_brake(conn, milestone) or fresh(bool(payload.get("has_plan_b")))
        if payload.get("has_plan_b"):
            state["has_plan_b"] = True
        on_result(
            state,
            signature=str(payload.get("signature") or ""),
            lint_only=bool(payload.get("lint_only")),
            passed_on_rerun=bool(payload.get("passed_on_rerun")),
            exit_code=int(payload.get("exit_code") or 1),
            committed=bool(payload.get("committed", True)),
            diff_hash=str(payload.get("diff_hash") or ""),
            root_cause=str(payload.get("root_cause") or ""),
            minutes=int(payload.get("minutes") or 0),
            output=str(payload.get("output") or ""),
        )
        save_brake(conn, milestone, workspace, state)
        lead = []
        if state["action"] == "heal":
            lead = heal_brief(str(payload.get("signature") or ""), load_playbooks(SEED))
    return {
        "milestone": milestone,
        "attempt": state["attempt"],
        "plan": state["plan"],
        "escalated": state["escalated"],
        "escalations": state["escalations"],
        "action": state["action"],
        "interrupted": state["interrupted"],
        "question_to": state["question_to"],
        "heal_brief": lead,
    }


def apply_escalation(conn, payload: dict, council: Council | None = None) -> dict:
    workspace = str(payload.get("workspace") or "")
    milestone = str(payload.get("milestone") or "")
    if not workspace or not milestone:
        raise ValueError("workspace and milestone are required")
    with transaction(conn):
        playbook = payload.get("playbook")
        result = decide(
            conn,
            workspace,
            milestone,
            str(payload.get("verdict") or ""),
            playbook,
            council=council,
            failed_plans=int(payload.get("failed_plans") or 0),
            stop_right=bool(payload.get("stop_right")),
        )
        if result["verdict"] in ("continue", "change_course") and playbook and playbook.get("standard_change") == "add_step":
            kind = str(playbook.get("kind") or "screen")
            current = latest_procedure(conn, kind) or {"kind": kind, "version": 1, "steps": ["reuse", "test"]}
            nxt = learn(current, "add_step", str(playbook.get("step") or ""))
            insert_procedure(conn, kind, nxt["version"], nxt["steps"], "2026-12-18T00:00:00Z")
            result["procedure_version"] = nxt["version"]
            result["procedure_steps"] = nxt["steps"]
        result["owner_message_rows"] = owner_message_count(conn, workspace, milestone)
    return result


def set_pause(conn, paused: bool) -> dict:
    with transaction(conn):
        if paused:
            pause(conn)
        else:
            resume(conn)
        claimed = claim(conn, ["job"])
    return {"paused": paused, "claimed": claimed}
