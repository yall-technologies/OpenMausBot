"""Store replies, run objection checks, and refuse a changed locked test."""

import hashlib
import json
import shlex
import subprocess
from pathlib import Path

from orchestrator.db.pushback_io import (
    ensure_milestone, insert_check, insert_note, insert_override, insert_reply,
    lock_test, locked_hash, set_state, state_of,
)
from orchestrator.db.tx import transaction
from orchestrator.memory_store import put as remember
from orchestrator.neutralize import disagreement, neutralize
from orchestrator.pushback import PushError, validate_reply
from orchestrator.reply_gate import GateError, review


def record_reply(conn, role: str, reply: dict) -> dict:
    validate_reply(reply, role)
    try:
        review(reply)
    except GateError as exc:
        raise PushError(str(exc)) from exc
    with transaction(conn):
        row_id = insert_reply(conn, role, json.dumps(reply), "2026-12-18T00:00:00Z")
    return {"id": row_id, "role": role}


def _run(command: str, worktree: Path) -> int:
    argv = shlex.split(command)
    if not argv or Path(argv[0]).name != "python3":
        raise PushError("an objection check runs python3")
    completed = subprocess.run(argv, cwd=worktree, capture_output=True, text=True, timeout=15, check=False)
    return completed.returncode


def record_objection(conn, worktree: Path, payload: dict) -> dict:
    milestone = str(payload.get("milestone") or "")
    workspace = str(payload.get("workspace") or "")
    claim = str(payload.get("claim") or "")
    command = str(payload.get("command") or "")
    test_file = str(payload.get("test_file") or "")
    if not milestone or not workspace or not claim:
        raise PushError("milestone, workspace, and claim are required")
    with transaction(conn):
        ensure_milestone(conn, milestone, workspace)
        if not command:
            blocked = bool(payload.get("stop_right"))
            insert_note(conn, milestone, claim, int(blocked), "2026-12-18T00:00:00Z")
            if blocked:
                set_state(conn, milestone, "failed")
        else:
            target = worktree / test_file
            if not target.is_file():
                raise PushError("objection check needs a real test file")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            code = _run(command, worktree)
            insert_check(conn, milestone, claim, test_file, command, digest)
            lock_test(conn, milestone, test_file, digest)
            blocked = code != 0
            if blocked:
                set_state(conn, milestone, "failed")
                remember(conn, kind="true_objection", title=claim, body=claim, trust="proven", workspace=workspace)
            insert_note(conn, milestone, claim, int(blocked), "2026-12-18T00:00:00Z")
    return {"blocked": blocked, "state": state_of(conn, milestone)[0]}


def gate_locked(conn, worktree: Path, milestone: str, path: str) -> dict:
    row = locked_hash(conn, milestone, path)
    if row is None:
        raise PushError("no locked test")
    current = hashlib.sha256((worktree / path).read_bytes()).hexdigest()
    if current != row[0]:
        raise PushError("locked test changed")
    return {"ok": True}


def preference(owner_text: str, table_exists: bool) -> dict:
    case = disagreement(owner_text, table_exists)
    return {"neutral": neutralize(owner_text), "architect": case["line"], "experts": case["experts"], "principle": case["principle"], "recommendation": case["recommendation"]}


def record_override(conn, owner_words: str, council_case: str) -> dict:
    if not owner_words.strip() or not council_case.strip():
        raise PushError("override needs the Owner words and the council case")
    with transaction(conn):
        row_id = insert_override(conn, owner_words, council_case, "2026-12-18T00:00:00Z")
    return {"id": row_id}
