"""Caps, acceptance files, and the tracker rows a step writes."""

from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.insert_step import insert_step
from orchestrator.db.step_statuses import previous_status, started_steps
from orchestrator.db.root_cause_io import insert_cause
from orchestrator.recall_judge import judge
from orchestrator.verdicts import PHRASES, record


def tokens(text: str) -> int:
    return len(text.split())


def brief(text: str) -> str:
    if tokens(text) > 3000:
        raise ValueError("a brief over 3000 tokens is refused")
    return text


def pack_text(text: str) -> str:
    if tokens(text) > 2400:
        raise ValueError("a context pack over 2400 tokens is refused")
    return text


def worker_result(text: str) -> str:
    if tokens(text) > 300:
        raise ValueError("re-request as references")
    return text


def file_length(lines: int) -> None:
    if lines > 300:
        raise ValueError("a new file is over 300 lines")


def begin_hands(paths: list[Path]) -> None:
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("acceptance tests must exist before the hands run")


def review_merge(text: str) -> str:
    line = "Would a maintainer of this repo merge this as it is"
    if line not in text:
        raise ValueError("sent back")
    return text


def accept_outcome(outcome: str) -> str:
    if outcome not in {"pass", "fail", "spec_conflict"}:
        raise ValueError(outcome)
    return outcome


def mark_step(conn, workspace: str, item_id: str, step: int, started_at: str, proof: str | None) -> str:
    previous = previous_status(conn, item_id, step - 1)
    status = "done"
    if step > 1 and previous != "done":
        status = "out_of_order"
        proof = None
    insert_step(conn, new_id(), workspace, item_id, step, status, proof, started_at)
    return status


def reach_ten(conn, workspace: str, item_id: str, started_at: str, proof: str) -> None:
    insert_step(conn, new_id(), workspace, item_id, 10, "done", proof, started_at)
    if 3 not in started_steps(conn, item_id):
        insert_step(conn, new_id(), workspace, item_id, 3, "skipped", None, started_at)


def remember_recall(conn, query: str, hits: list[str], when: str) -> str:
    from orchestrator.db.pack_io import insert_recall
    row_id = new_id()
    insert_recall(conn, row_id, query, ",".join(hits), when)
    return row_id


def accept_council(reply: dict) -> dict:
    if "used_memory" not in reply:
        raise ValueError("a council reply needs used_memory")
    return reply


def close_note(text: str) -> str:
    ending = "Say right, partly or wrong."
    if not text.endswith(ending):
        raise ValueError("the note must end with the verdict line")
    return text


CAUSES = ("gate", "review", "escalation", "owner_wrong", "audit")


def record_causes(conn, now: str) -> list[str]:
    made = []
    for kind in CAUSES:
        made.append(insert_cause(
            conn, kind=kind, failure_ref=new_id(), workspace="app1", role="qa-release", tag="process",
            method="rule", evidence={"replay_ids": [], "changed": kind, "before": "fail", "after": "cause"},
            now=now,
        ))
    return made


def night_first(rows: list[dict], today: str) -> list[dict]:
    visible = []
    for row in rows:
        if row["status"] == "fixed" and not _within(row.get("fixed_at"), today):
            continue
        visible.append(row)
    first = [row for row in visible if row["times_said"] >= 2 or row["status"] == "recurred"]
    rest = [row for row in visible if row not in first]
    return first + rest


def _within(fixed_at: str | None, today: str) -> bool:
    if not fixed_at:
        return True
    return (date_num(today) - date_num(fixed_at)) < 14


def date_num(value: str) -> int:
    year, month, day = value[:10].split("-")
    return int(year) * 372 + int(month) * 31 + int(day)
