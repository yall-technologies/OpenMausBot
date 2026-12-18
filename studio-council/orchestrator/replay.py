"""One job: replay a failure in a throwaway worktree, changing exactly one thing."""

import hashlib
import json
import shutil
from pathlib import Path

from orchestrator.db import root_cause_io as io
from orchestrator.replay_jail import JailDenial, run as run_jailed

MAX_REPLAYS = 3


class ReplayRefused(Exception):
    pass


class ReplayQueued(Exception):
    def __init__(self, replay_id: str):
        self.replay_id = replay_id
        super().__init__(replay_id)


def fingerprint(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            found[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def held_back(copy: Path) -> str:
    spec = json.loads((copy / "check.json").read_text())
    argv = spec.get("argv")
    if not isinstance(argv, list):
        raise ReplayRefused("check.json argv is missing")
    try:
        completed = run_jailed(copy, argv)
    except JailDenial as error:
        raise ReplayRefused(str(error)) from error
    return "pass" if completed.returncode == 0 else "fail"


def apply_one(copy: Path, change: dict) -> str:
    if len(change) != 1:
        raise ReplayRefused("a replay changes exactly one thing")
    key, value = next(iter(change.items()))
    brief_path = copy / "brief.json"
    brief = json.loads(brief_path.read_text())
    if brief.get(key) == value:
        raise ReplayRefused("the one change did not change the brief")
    brief[key] = value
    brief_path.write_text(json.dumps(brief, sort_keys=True))
    return f"{key}={value}"


def run(conn, failure_ref: str, worktree: Path, change: dict, *, night: bool, local_audit: bool, now: str) -> dict:
    if io.pending_replays(conn, failure_ref) >= MAX_REPLAYS:
        raise ReplayRefused("a fourth replay for one failure is refused")
    if not night and not local_audit:
        queued = io.enqueue_replay(conn, failure_ref, json.dumps(change), now)
        raise ReplayQueued(queued)
    before_tree = fingerprint(worktree)
    before = _checked(worktree, None, before_tree)
    after, changed = _checked(worktree, change, before_tree)
    replay_id = io.insert_replay(conn, failure_ref, changed, before, after, str(worktree), now)
    return {"id": replay_id, "changed": changed, "before": before, "after": after}


def _checked(worktree: Path, change: dict | None, before_tree: dict[str, str]) -> str | tuple[str, str]:
    copy_parent = worktree.parent / f".replay-{io.new_id()}"
    try:
        copy = copy_parent / "work"
        shutil.copytree(worktree, copy)
        changed = None
        if change is not None:
            changed = apply_one(copy, change)
        result = held_back(copy)
        if fingerprint(worktree) != before_tree:
            raise ReplayRefused("the real worktree was touched")
        if change is not None:
            differed = [name for name, digest in fingerprint(copy).items() if before_tree.get(name) != digest]
            if differed != ["brief.json"]:
                raise ReplayRefused("replay changed more than one file")
        if change is None:
            return result
        return result, changed
    finally:
        if copy_parent.exists():
            shutil.rmtree(copy_parent)
