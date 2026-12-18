"""One job: tag a failure by the first root-cause test that proves a cause."""

import json
from datetime import datetime, timedelta
from pathlib import Path

from orchestrator import replay
from orchestrator.db import root_cause_io as io

PENDING = "pending"
ORDER = ("tool", "process", "unmeasured", "recall", "spec", "prompt", "model", "gap", "unknown")


def _overlap(query: str, body: str) -> float:
    left = set(query.lower().split())
    if not left:
        return 0.0
    right = set((body or "").lower().split())
    return len(left & right) / len(left)


def _since(now: str) -> str:
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S") - timedelta(days=7)
    return moment.strftime("%Y-%m-%d %H:%M:%S")


def unknown_share_triggers(conn, now: str) -> bool:
    since = _since(now)
    tags = io.tags_since(conn, since)
    if not tags or (tags.count("unknown") / len(tags)) <= 0.10:
        return False
    if not io.trigger_exists(conn, since):
        io.insert_trigger(conn, f"{tags.count('unknown')}/{len(tags)}", now)
    return True


def _tool(conn, row, **_):
    gate = io.gate(conn, row["failure_ref"])
    signature = "" if gate is None else (gate["failure_signature"] or "")
    if any(death in signature for death in io.TOOL_DEATHS):
        return True, {"changed": f"environment:{signature}", "before": signature, "after": signature, "replay_ids": []}
    return False, {}


def _process(conn, row, **_):
    if io.bad_steps(conn, row["item_id"]) or io.coverage_missing(conn, row["workspace"]):
        why = "skipped or coverage missing"
        return True, {"changed": why, "before": why, "after": why, "replay_ids": []}
    return False, {}


def _unmeasured(conn, row, **_):
    if io.check_count(conn, row["milestone_id"]) == 0:
        why = "no runnable check"
        return True, {"changed": why, "before": why, "after": why, "replay_ids": []}
    return False, {}


def _replay(conn, row, change: dict, *, night: bool, local_audit: bool, now: str):
    try:
        done = replay.run(
            conn, row["failure_ref"], Path(row["worktree"]), change,
            night=night, local_audit=local_audit, now=now,
        )
    except replay.ReplayQueued:
        return PENDING
    if done["after"] != "pass":
        return False, {}
    return True, done


def _recall(conn, row, *, night: bool, local_audit: bool, now: str):
    returned = set(json.loads(io.brief(conn, row["item_id"])["returned_ids"]))
    ranked = sorted(
        (( _overlap(row["text"], item["body"]), item["id"], item["trust"]) for item in io.memory_rows(conn)),
        reverse=True,
    )[:5]
    for score, memory_id, trust in ranked:
        if score <= 0 or trust != "proven" or memory_id in returned:
            continue
        got = _replay(conn, row, {"added_memory": memory_id}, night=night, local_audit=local_audit, now=now)
        if got == PENDING:
            return PENDING
        proved, extra = got
        if proved:
            io.mark_miss(conn, row["event_id"], now)
            return True, extra
    return False, {}


def _spec(conn, row, **_):
    missing = json.loads(io.brief(conn, row["item_id"])["intent_missing"])
    if missing:
        shown = json.dumps(missing)
        return True, {"changed": "intent.missing", "before": "missing", "after": shown, "replay_ids": []}
    if io.locked_passed(conn, row["milestone_id"]) and io.owner_verdict(conn, row["item_id"]) == "wrong":
        return True, {"changed": "owner said wrong", "before": "tests passed", "after": "wrong", "replay_ids": []}
    return False, {}


def _prompt(conn, row, *, night, local_audit, now):
    return _replay(conn, row, {"compiled_from": "owner_words"}, night=night, local_audit=local_audit, now=now)


def _model(conn, row, *, night, local_audit, now):
    return _replay(conn, row, {"hands_model": "other-hands"}, night=night, local_audit=local_audit, now=now)


def _gap(conn, row, **_):
    if any(_overlap(row["text"], item["body"]) > 0 for item in io.memory_rows(conn)):
        return False, {}
    why = "no memory for this failure"
    return True, {"changed": why, "before": "gap", "after": "lesson", "replay_ids": []}


def _unknown(conn, row, **_):
    why = "unresolved"
    return True, {"changed": why, "before": why, "after": "andy", "replay_ids": []}


_TESTS = {
    "tool": _tool, "process": _process, "unmeasured": _unmeasured, "recall": _recall,
    "spec": _spec, "prompt": _prompt, "model": _model, "gap": _gap, "unknown": _unknown,
}


def _pack(extra: dict, ran: list[str], results: dict) -> dict:
    replay_ids = list(extra.get("replay_ids") or [])
    if extra.get("id"):
        replay_ids.append(extra["id"])
    return {
        "replay_ids": replay_ids,
        "changed": extra.get("changed"),
        "before": extra.get("before"),
        "after": extra.get("after"),
        "tests_ran": ran,
        "results": results,
    }


def classify(conn, failure_ref: str, *, night: bool = False, local_audit: bool = False, now: str) -> dict:
    owns = not conn.in_transaction
    if owns:
        conn.execute("BEGIN IMMEDIATE")
    try:
        result = _classify(conn, failure_ref, night=night, local_audit=local_audit, now=now)
    except Exception:
        if owns:
            conn.rollback()
        raise
    if owns:
        conn.commit()
    return result


def _classify(conn, failure_ref: str, *, night: bool, local_audit: bool, now: str) -> dict:
    row = io.failure(conn, failure_ref)
    ran: list[str] = []
    results: dict[str, bool] = {}
    for name in ORDER:
        ran.append(name)
        got = _TESTS[name](conn, row, night=night, local_audit=local_audit, now=now)
        if got == PENDING:
            return {"tag": None, "tests_ran": ran, "queued": True}
        proved, extra = got
        results[name] = proved
        if not proved:
            continue
        evidence = _pack(extra, ran, results)
        method = "replay" if evidence["replay_ids"] else ("andy" if name == "unknown" else "rule")
        io.insert_cause(
            conn, kind=row["failure_kind"], failure_ref=failure_ref, workspace=row["workspace"],
            role=row["role"], tag=name, method=method, evidence=evidence, now=now,
        )
        if name == "unknown":
            io.insert_escalation(conn, row["workspace"], row["milestone_id"], now)
        if name == "gap":
            io.insert_lesson(conn, row["text"], row["workspace"], now)
        unknown_share_triggers(conn, now)
        return {"tag": name, "tests_ran": ran, "results": results, "evidence": evidence}
    raise RuntimeError("root cause tests did not stop")
