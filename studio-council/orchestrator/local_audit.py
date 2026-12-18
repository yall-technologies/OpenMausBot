"""One job: pause one workspace, write the audit, and resume or escalate."""

import os
import subprocess
from datetime import datetime
from pathlib import Path

from orchestrator.db import audit_io, improve_io
from orchestrator.db.ids import new_id
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.fix_files import unified_diff
from orchestrator.root_cause import classify

PHRASES = ("local audit", "audit this", "stop and audit")


def match(text: str) -> str | None:
    folded = text.strip()
    lower = folded.lower()
    for phrase in PHRASES:
        if lower.startswith(phrase):
            return folded[len(phrase):].strip()
    return None


def take(text: str, splitter) -> dict:
    hit = match(text)
    if hit is not None:
        return {"audit": hit}
    return splitter(text)


def targets(conn, words: str) -> list[str]:
    if words == "everything":
        return audit_io.workspaces(conn)
    if words and audit_io.workspace_exists(conn, words.split()[0]):
        return [words.split()[0]]
    last = audit_io.last_intake(conn)
    if last:
        return [last]
    failed = audit_io.last_failure(conn)
    return [failed] if failed else []


def _interrupt(slug: str) -> str:
    root = os.environ.get("OMB_DIR")
    if not root:
        return "interrupt not run: OMB_DIR is unset"
    script = Path(root) / "bin" / "omb"
    if not script.is_file():
        return "interrupt not run: no omb in OMB_DIR"
    completed = subprocess.run([str(script), "bots", "interrupt", slug], capture_output=True, text=True, check=False)
    return (completed.stdout or completed.stderr).strip() or f"exit {completed.returncode}"


def _report(conn, studio: Path, workspace: str, now: str) -> tuple[Path, str | None]:
    events = audit_io.timeline(conn, workspace)
    skipped = audit_io.skipped_steps(conn, workspace)
    ref = audit_io.latest_failure_ref(conn, workspace)
    tag = None
    if ref:
        tag = audit_io.cause_tag(conn, ref)
        if tag is None:
            tag = classify(conn, ref, local_audit=True, now=now).get("tag")
    words = audit_io.owner_words(conn, workspace)
    title = audit_io.plan_title(conn, workspace)
    drift = [] if words and words in title or title in words else [f"{words} | {title}"]
    failures = audit_io.recent_failures(conn, workspace)
    signatures = [row["signature"] or "" for row in failures]
    shared = len(set(signatures)) == 1 and bool(signatures)
    cause = tag or "none"
    text = "\n".join([
        f"what is going wrong: {ref or 'no open failure'}",
        f"why: {cause} {skipped} skipped steps",
        "timeline: " + ", ".join(row["id"] for row in events),
        f"step compliance: {skipped}",
        f"replay: {cause}",
        "drift: " + ("; ".join(drift) or "none"),
        "last five: " + ", ".join(signatures) + f" shared {'yes' if shared else 'no'}",
        "fixes:",
        "1. restore the skipped step time 10 minutes",
        "2. add the missing check time 15 minutes",
        "3. replay the failure time 20 minutes",
        "revised plan:",
        "1. run the check that failed",
        "next: apply the top fix",
        "Say right, partly or wrong.",
    ]) + "\n"
    folder = studio / "reports" / "audit"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{workspace}-{now.replace(' ', 'T').replace(':', '')}.md"
    path.write_text(text)
    return path, cause


def start(conn, studio: Path, words: str, now: str, started_by: str) -> dict:
    chosen = targets(conn, words)
    audits = []
    for slug in chosen:
        if audit_io.open_audit(conn, slug) is not None:
            continue
        report, cause = _report(conn, studio, slug, now)
        audit_id = new_id()
        audit_io.insert_audit(conn, {
            "id": audit_id, "workspace": slug, "started_by": started_by, "trigger": words or "button",
            "state": "running", "cause_id": cause, "report_path": str(report), "started_at": now,
        })
        audit_io.pause(conn, slug)
        note = _interrupt(slug)
        audits.append({"id": audit_id, "workspace": slug, "report": str(report), "interrupt": note})
    names = ", ".join(item["workspace"] for item in audits) or "nothing"
    return {"audits": audits, "line": f"Paused {names}. Auditing now. Back within 20 minutes."}


def resume(conn, audit_id: str, now: str, hold_text: str = "") -> dict:
    row = audit_io.audit(conn, audit_id)
    if hold_text.strip().lower() == "hold":
        audit_io.set_audit(conn, audit_id, "held", None)
        return {"status": "held"}
    report = Path(row["report_path"]).read_text()
    if "standard_v1.md" in report or "guards.py" in report:
        audit_io.set_audit(conn, audit_id, "held", None)
        return {"status": "held", "reason": "Andy decides"}
    audit_io.clear_pause(conn, row["workspace"])
    audit_io.set_audit(conn, audit_id, "resumed", now)
    return {"status": "resumed"}


def expire(conn, studio: Path, audit_id: str, now: str) -> dict:
    row = audit_io.audit(conn, audit_id)
    started = datetime.strptime(row["started_at"], "%Y-%m-%d %H:%M:%S")
    current = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    if row["state"] == "resumed" or (current - started).total_seconds() < 21 * 60:
        return {"status": row["state"]}
    from orchestrator.db.root_cause_io import insert_escalation
    insert_escalation(conn, row["workspace"], None, now)
    case_id = "audit" + audit_id.replace("-", "")[:12]
    target = "control/prompts/audit.txt"
    diff = unified_diff(target, "", "run the failed check\n")
    diff_path = studio / "control" / "diffs" / f"{case_id}.diff"
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text(diff)
    case_file = f"evals/cases/proposed/{case_id}.yaml"
    (studio / case_file).parent.mkdir(parents=True, exist_ok=True)
    (studio / case_file).write_text(f"description: {case_id}\nvars:\n  input: '{{}}'\nassert:\n  - type: is-json\n")
    improve_io.insert_case(
        conn, case_id=case_id, born_from=audit_id, role="engineering", file=case_file,
        sha256=case_id, held_out=0, now=now,
    )
    improvement = improve_io.insert_improvement(conn, {
        "kind": "process", "target_path": target, "diff_path": str(diff_path.relative_to(studio)),
        "case_id": case_id, "proposer": "local_audit",
    })
    audit_io.set_audit(conn, audit_id, "escalated", now)
    return {"status": "escalated", "improvement": improvement}


def scan(conn, studio: Path, now: str) -> list[str]:
    made = []
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    since = (moment.replace(hour=0, minute=0, second=0)).strftime("%Y-%m-%d %H:%M:%S")
    reasons = []
    for row in audit_io.repeated_signatures(conn, since):
        reasons.append((row["workspace"], f"signature {row['signature']}"))
    for slug in audit_io.wrong_pairs(conn):
        reasons.append((slug, "two wrong verdicts"))
    for row in audit_io.loud_complaints(conn):
        reasons.append((row["about"], f"complaint {row['id']}"))
    for name in audit_io.reaudit_names(conn):
        reasons.append((None, f"reaudit {name}"))
    for workspace, reason in reasons:
        if workspace and not audit_io.workspace_exists(conn, workspace):
            continue
        if audit_io.open_audit(conn, workspace) is not None:
            continue
        if workspace:
            report, cause = _report(conn, studio, workspace, now)
        else:
            report, cause = studio / "reports" / "audit" / "system.md", None
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text("what is going wrong: system\nwhy: reaudit\nfixes:\n1. look time 5 minutes\n2. check time 5 minutes\n3. record time 5 minutes\nrevised plan:\n1. audit\nnext: wait\nSay right, partly or wrong.\n")
        audit_id = new_id()
        audit_io.insert_audit(conn, {
            "id": audit_id, "workspace": workspace, "started_by": "itself", "trigger": reason,
            "state": "running", "cause_id": cause, "report_path": str(report), "started_at": now,
        })
        if workspace:
            audit_io.pause(conn, workspace)
        made.append(audit_id)
    return made


def ensure_workspace(conn, slug: str, path: str, now: str) -> None:
    if not audit_io.workspace_exists(conn, slug):
        insert_workspace(conn, slug, slug, slug, path, f"branch-{slug}", now)
