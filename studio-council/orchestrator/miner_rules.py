"""Shadow runs, reworded cases, and the memory report around the miner."""

from importlib.util import find_spec
from pathlib import Path

from orchestrator.db.fresh_io import correct_turn, insert_golden, insert_shadow, mirror_turns, original_text
from orchestrator.db.ids import new_id
from orchestrator.db.improve_io import insert_case
from orchestrator.db.list_ledger import current, history
from orchestrator.ledger_writer import add


def profile(rows: list[dict]) -> list[dict]:
    return [row for row in rows if not row.get("valid_to")]


def pack_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if not row.get("valid_to")]


def reword(text: str) -> list[str]:
    return [
        f"The situation was: {text}",
        f"He had already said: {text}",
        f"The same case, said again: {text}",
    ]


def write_rewords(conn, studio: Path, correction: str, now: str) -> list[str]:
    made = []
    for index, text in enumerate(reword(correction)):
        case_id = f"reword{index}" + new_id().replace("-", "")[:8]
        path = studio / "evals" / "cases" / f"{case_id}.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"description: {text}\n")
        insert_case(
            conn, case_id=case_id, born_from=correction, role="office", file=str(path),
            sha256=case_id, held_out=0, now=now,
        )
        made.append(case_id)
    return made


def shadow(conn, improvement_id: str, message_id: str, live: str, candidate: str, messages: int, hours: int, held_out_pass: bool, shadow_pass: bool, now: str) -> dict:
    insert_shadow(conn, new_id(), improvement_id, message_id, live, candidate, now)
    ran = messages >= 50 or hours >= 24
    return {"delivered": False, "promote": ran and held_out_pass and shadow_pass}


def append_lesson(steps: list[dict], item: str, case_id: str) -> list[dict]:
    if not case_id:
        raise ValueError("a lesson needs its source case")
    return steps + [{"item": item, "case_id": case_id}]


def rewrite_playbook(old: list, new: list) -> list:
    if len(new) != len(old) + 1 or new[:len(old)] != old:
        raise ValueError("a playbook gains one item and is not rewritten")
    return new


def merge_exact(items: list[str]) -> list[str]:
    kept = []
    for item in items:
        if item not in kept:
            kept.append(item)
    return kept


def cluster_unlabelled(moments: list[dict]) -> dict | None:
    unlabelled = [row for row in moments if not row.get("quote")]
    if len(unlabelled) < 5:
        return None
    return {"cause": "repeated", "examples": [row["id"] for row in unlabelled[:5]], "via_fix": True}


def improve_loop(flags: list[str], families: list[str]) -> dict:
    if not flags or families is None:
        raise ValueError("the loop uses the miner triggers and the family")
    return {"triggers": list(flags), "family": list(families)}


def catch_gate(conn, studio: Path, kind: str, now: str) -> str:
    if kind not in {"stale", "contradiction", "phantom_action", "re_ask"}:
        raise ValueError(kind)
    case_id = kind + new_id().replace("-", "")[:8]
    path = studio / "evals" / "cases" / f"{case_id}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"description: {kind}\n")
    insert_case(conn, case_id=case_id, born_from=kind, role="office", file=str(path), sha256=case_id, held_out=0, now=now)
    return case_id


def remember(conn, topic: str, statement: str, quote: str, source: str, kind: str, said_at: str) -> str:
    row_id = add(conn, topic, statement, quote, source, kind, said_at)
    insert_golden(conn, "ask-" + row_id[:8], topic, said_at)
    return row_id


def fix_heard(conn, turn_id: str, corrected: str) -> str:
    correct_turn(conn, turn_id, corrected)
    return original_text(conn, turn_id)


def copy_cloud(conn) -> int:
    return mirror_turns(conn)


def stores() -> tuple[str, ...]:
    return ("tracker.db",)


def outside_recorders() -> list[str]:
    return [name for name in ("langfuse", "opik") if find_spec(name) is not None]


def memory_line(counts: dict) -> tuple[str, bool]:
    line = (
        "13 MEMORY logged {logged} / replaced {replaced} / corrections {corrections}"
        " / came back {came_back} / two answers {two_answers} / rules none {rules_none}"
    ).format(**counts)
    red = any(counts[key] for key in ("came_back", "two_answers", "rules_none"))
    if red:
        line += " RED"
    return line, red
