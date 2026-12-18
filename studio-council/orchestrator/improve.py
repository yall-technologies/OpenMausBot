"""One job: propose a fix, prove it red then green, and merge it only with evidence."""

import json
from pathlib import Path

from orchestrator.db import improve_io as io
from orchestrator.evals_run import parse_case, run_case, run_suite
from orchestrator.fix_files import apply_patch, commit_paths, unified_diff
from orchestrator.rule_provenance import blocked_addition

LOCK_TESTS = ("tool", "process", "unmeasured", "recall", "spec", "prompt")
SOURCES = ("root_causes", "complaint", "night", "local_audit")


class ProposalRefused(Exception):
    pass


def model_lock_holds(evidence: dict) -> bool:
    results = evidence.get("results") or {}
    return all(results.get(name) is False for name in LOCK_TESTS)


def needs_shadow(kind: str, path: str) -> bool:
    return kind in ("prompt", "model_route") or "soul" in path or "routing" in path


def inspector_packet(diff: str, case_text: str, before: str, after: str) -> dict:
    return {"diff": diff, "failing_case": case_text, "scores": [before, after]}


def _rules(root: Path) -> dict:
    return json.loads((root / "control" / "protected_paths.json").read_text())


def _owner_locked(path: str, rules: dict) -> bool:
    return any(path == item or path.endswith(item) for item in rules["owner_lock"])


def _protected(path: str, diff: str, rules: dict) -> list[str]:
    return [item for item in rules["andy_and_inspector"] if item and (item in path or item in diff)]


def _transaction(conn, work):
    owns = not conn.in_transaction
    if owns:
        conn.execute("BEGIN IMMEDIATE")
    try:
        result = work()
    except Exception:
        if owns:
            conn.rollback()
        raise
    if owns:
        conn.commit()
    return result


def propose(conn, *, root: Path, now: str, phoenix_url: str, kind: str, target_path: str, new_text: str,
            case_text: str, case_id: str, proposer: str, source: str, adds_step: int = 0,
            removal_considered: str | None = None, parking_considered: str | None = None,
            root_cause_id: str | None = None, complaint_id: str | None = None) -> dict:
    def work():
        return _propose(
            conn, root=root, now=now, phoenix_url=phoenix_url, kind=kind, target_path=target_path,
            new_text=new_text, case_text=case_text, case_id=case_id, proposer=proposer, source=source,
            adds_step=adds_step, removal_considered=removal_considered, parking_considered=parking_considered,
            root_cause_id=root_cause_id, complaint_id=complaint_id,
        )
    return _transaction(conn, work)


def _propose(conn, *, root, now, phoenix_url, kind, target_path, new_text, case_text, case_id, proposer, source,
             adds_step, removal_considered, parking_considered, root_cause_id, complaint_id) -> dict:
    rules = _rules(root)
    if _owner_locked(target_path, rules):
        raise ProposalRefused("the Standard and guards.py stay under the Owner lock")
    if source not in SOURCES:
        raise ProposalRefused("a proposal names its source")
    considered = removal_considered or parking_considered
    if adds_step and not considered:
        raise ProposalRefused("a step-adding proposal needs removal_considered (parking_considered)")
    if kind == "model_route":
        raw = io.cause_evidence(conn, root_cause_id or "")
        if raw is None or not model_lock_holds(json.loads(raw)):
            raise ProposalRefused("model_route is locked until the earlier tests ran and failed")
    if not target_path.startswith("control/"):
        raise ProposalRefused("the change is a file under control/")
    target = root / target_path
    old = target.read_text() if target.exists() else ""
    diff = unified_diff(target_path, old, new_text)
    blocked = blocked_addition(conn, target_path, diff)
    if blocked:
        raise ProposalRefused("a stop with none of the Owner's words: " + blocked)
    case_path = root / "evals" / "cases" / "proposed" / f"{case_id}.yaml"
    case_path.parent.mkdir(parents=True, exist_ok=True)
    case_path.write_text(case_text)
    if run_case(parse_case(case_text), root):
        case_path.unlink()
        raise ProposalRefused("a case that already passes is rejected")
    held = _protected(target_path, diff, rules)
    diff_path = root / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    fast = run_suite(conn, root, "fast", now=now, phoenix_url=phoenix_url, force=True)
    case_row = io.case_by_id(conn, case_id)
    if case_row is None:
        raise ProposalRefused("the new case was not recorded")
    reason = f"held for Andy and the inspector: {', '.join(held)}" if held else None
    improvement_id = io.insert_improvement(conn, {
        "root_cause_id": root_cause_id, "complaint_id": complaint_id, "kind": kind, "target_path": target_path,
        "diff_path": str(diff_path.relative_to(root)), "case_id": case_id, "proposer": proposer,
        "run_before": fast["id"], "reason": reason,
    })
    return {"id": improvement_id, "held_for": reason, "run_before": fast["id"]}


def advance(conn, improvement_id: str, root: Path, *, now: str, phoenix_url: str) -> dict:
    def work():
        return _advance(conn, improvement_id, root, now=now, phoenix_url=phoenix_url)
    return _transaction(conn, work)


def _advance(conn, improvement_id: str, root: Path, *, now: str, phoenix_url: str) -> dict:
    row = io.get_improvement(conn, improvement_id)
    if row is None:
        raise ProposalRefused("unknown improvement")
    if (row["reason"] or "").startswith("held for Andy"):
        raise ProposalRefused("held for Andy and the inspector")
    diff = (root / row["diff_path"]).read_text()
    case = parse_case((root / io.case_by_id(conn, row["case_id"])["file"]).read_text())
    held_before = run_suite(conn, root, "held_out", now=now, phoenix_url=phoenix_url, force=True)
    before = io.run_score(conn, row["run_before"])
    applied = False
    try:
        apply_patch(root, diff)
        applied = True
        new_ok = run_case(case, root)
        fast = run_suite(conn, root, "fast", now=now, phoenix_url=phoenix_url, force=True)
        held_after = run_suite(conn, root, "held_out", now=now, phoenix_url=phoenix_url, force=True)
    finally:
        if applied:
            apply_patch(root, diff, reverse=True)
    blockers = []
    if not new_ok:
        blockers.append("new case failed")
    if fast["passed"] < before["passed"]:
        blockers.append("fast dropped")
    if held_after["passed"] < held_before["passed"]:
        blockers.append("held_out dropped")
    score_before = f"fast {before['passed']}/{before['total']}; held {held_before['passed']}/{held_before['total']}"
    score_after = f"fast {fast['passed']}/{fast['total']}; held {held_after['passed']}/{held_after['total']}"
    if blockers:
        io.set_status(conn, improvement_id, "rejected", now=now, reason="; ".join(blockers))
        return {"status": "rejected", "blockers": blockers}
    io.set_run_after(conn, improvement_id, fast["id"])
    return {"status": "proposed", "blockers": [], "packet": inspector_packet(diff, case["id"], score_before, score_after)}


def merge(conn, improvement_id: str, root: Path, *, now: str, reviewer: str, decision: str) -> dict:
    def work():
        return _merge(conn, improvement_id, root, now=now, reviewer=reviewer, decision=decision)
    return _transaction(conn, work)


def _merge(conn, improvement_id: str, root: Path, *, now: str, reviewer: str, decision: str) -> dict:
    row = io.get_improvement(conn, improvement_id)
    if row is None:
        raise ProposalRefused("unknown improvement")
    if not row["run_before"] or not row["run_after"]:
        raise ProposalRefused("merge needs the red run and the green run")
    if (row["reason"] or "").startswith("held for Andy"):
        raise ProposalRefused("held for Andy and the inspector")
    if decision not in ("approve", "reject"):
        raise ProposalRefused("the inspector answers approve or reject")
    if reviewer == row["proposer"]:
        raise ProposalRefused("reviewer is the proposer")
    diff = (root / row["diff_path"]).read_text()
    case_text = (root / io.case_by_id(conn, row["case_id"])["file"]).read_text()
    before = io.run_score(conn, row["run_before"])
    after = io.run_score(conn, row["run_after"])
    packet = inspector_packet(
        diff, case_text, f"fast {before['passed']}/{before['total']}", f"fast {after['passed']}/{after['total']}",
    )
    if set(packet) != {"diff", "failing_case", "scores"}:
        raise ProposalRefused("the inspector sees only the evidence")
    if decision == "reject":
        io.set_status(conn, improvement_id, "rejected", now=now, reason="inspector rejected")
        return {"status": "rejected", "packet": packet}
    if needs_shadow(row["kind"], row["target_path"]) and not io.shadow_won(conn, improvement_id):
        raise ProposalRefused("shadow has not been won")
    if io.trial_on_path(conn, row["target_path"]):
        io.set_status(conn, improvement_id, "proposed", now=now, reason="held: one trial per file")
        return {"status": "proposed", "reason": "held: one trial per file", "packet": packet}
    if _owner_locked(row["target_path"], _rules(root)):
        raise ProposalRefused("the Standard and guards.py stay under the Owner lock")
    apply_patch(root, diff)
    sha = commit_paths(root, [row["target_path"]], f"trial {improvement_id}")
    io.set_status(conn, improvement_id, "trial", now=now, reason="inspector approved", commit_sha=sha)
    io.set_reviewer(conn, improvement_id, reviewer)
    return {"status": "trial", "commit_sha": sha, "packet": packet}


def shadow(conn, improvement_id: str, root: Path, messages: list[dict], *, now: str) -> dict:
    row = io.get_improvement(conn, improvement_id)
    live = root / row["target_path"]
    before = live.read_bytes()
    live_score = _score(before.decode(), messages)
    candidate = _candidate(root, (root / row["diff_path"]).read_text(), row["target_path"])
    candidate_score = _score(candidate, messages)
    won = int(bool(messages) and candidate_score >= live_score)
    for message in messages:
        live_hit = "hit" if message["keyword"] in before.decode() else "miss"
        shadow_hit = "hit" if message["keyword"] in candidate else "miss"
        io.insert_shadow(
            conn, improvement_id=improvement_id, message_id=message.get("id") or message["keyword"],
            live_result=live_hit, shadow_result=shadow_hit, now=now,
        )
    if live.read_bytes() != before:
        raise ProposalRefused("shadow wrote the live file")
    return {"won": won, "delivered": 0, "live_score": live_score, "candidate_score": candidate_score}


def _score(text: str, messages: list[dict]) -> float:
    if not messages:
        return 0.0
    hits = sum(1 for message in messages if message["keyword"] in text)
    return 100.0 * hits / len(messages)


def _candidate(root: Path, diff: str, target: str) -> str:
    import tempfile
    with tempfile.TemporaryDirectory() as raw:
        copy = Path(raw)
        dest = copy / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        source = root / target
        dest.write_text(source.read_text() if source.exists() else "")
        apply_patch(copy, diff)
        return dest.read_text()


def distill_win(conn, milestone_id: str, *, now: str) -> str | None:
    def work():
        milestone = io.milestone_title(conn, milestone_id)
        if milestone is None or not milestone["title"].startswith("L "):
            return None
        gates = io.milestone_gates(conn, milestone_id)
        if not gates or gates[0]["exit_code"] != 0:
            return None
        existing = io.latest_procedure(conn, milestone_id)
        if existing:
            return f"{existing['kind']}:{existing['version']}"
        return io.insert_procedure(conn, milestone_id, json.dumps([milestone["title"]]), now)
    return _transaction(conn, work)
