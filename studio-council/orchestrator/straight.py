"""Store a question, a gate failure, a bluff case, and a re-audit."""

from pathlib import Path

from orchestrator.complaints import cosine
from orchestrator.db.ids import new_id
from orchestrator.db.improve_io import insert_case
from orchestrator.db.pack_io import insert_grounding, insert_question, insert_reaudit, questions
from orchestrator.db.root_cause_io import insert_cause
from orchestrator.ledger_writer import add


def log_reply(conn, pack_id: str, replied_at: str, result: str, failed_check: str | None, asked: int) -> str:
    row_id = new_id()
    insert_grounding(conn, row_id, pack_id, replied_at, result, failed_check, asked)
    return row_id


def note_failure(conn, reason: str, now: str) -> str:
    return insert_cause(
        conn, kind="gate", failure_ref=new_id(), workspace=None, role="ceo", tag="prompt",
        method="rule", evidence={"replay_ids": [], "changed": "reply", "before": reason, "after": "rejected"},
        now=now,
    )


def store_question(conn, text: str, answer: str, asked_at: str) -> str:
    for earlier in questions(conn):
        if cosine(text, earlier[0]) >= 0.85:
            raise ValueError("that question was already asked")
    row_id = new_id()
    insert_question(conn, row_id, text, asked_at, answer)
    add(conn, "question." + row_id, answer, answer, answer, "fact", asked_at)
    return row_id


def watch(conn, replies: int, bluffs: int, repeated: int, now: str) -> bool:
    from orchestrator.reply_shape import needs_reaudit
    if not needs_reaudit(replies, bluffs, repeated):
        return False
    insert_reaudit(conn, new_id(), f"{bluffs} of {replies}, repeated {repeated}", now)
    return True


def catch_bluff(conn, studio: Path, reason: str, now: str) -> str:
    case_id = "bluff" + new_id().replace("-", "")[:12]
    path = studio / "evals" / "cases" / f"{case_id}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"description: {reason}\n")
    insert_case(conn, case_id=case_id, born_from=reason, role="ceo", file=str(path), sha256=case_id, held_out=0, now=now)
    return case_id
