"""Label a new ledger row against the current one, then sweep copies of the old words."""

from pathlib import Path

from orchestrator.db import ids
from orchestrator.db.insert_complaint import insert_complaint
from orchestrator.db.list_ledger import close_row, current
from orchestrator.db.memory_body import archive, hits
from orchestrator.db.mining_io import insert_correction
from orchestrator.db.pair_log import add_source, insert_pair

FAMILIES = {
    "deepseek-v4.1-flash:1214": "deepseek",
    "kimi-k3.1-pro": "kimi",
    "minimax-m3.1-flash": "minimax",
    "glm-5.4": "glm",
}
APPLIED = {"same", "refines", "replaces", "unrelated"}
PLACES = ("control", "souls", "brief_templates", "playbooks", "procedures")


def label_pair(conn, old_id: str, new_id: str | None, label: str, *, extractor: str, labeler: str, message_id: str | None = None) -> dict:
    if FAMILIES.get(extractor, extractor) == FAMILIES.get(labeler, labeler):
        raise ValueError("the labeler is a different family from the extractor")
    logged = label
    applied = label
    if label == "unsure":
        applied = "replaces"
        logged = "replaced_unsure"
    if applied not in APPLIED:
        raise ValueError(applied)
    insert_pair(conn, old_id, new_id, logged, 0)
    if applied == "same":
        if not message_id:
            raise ValueError("a same label names the second message")
        add_source(conn, old_id, message_id)
        return {"label": applied, "log": logged, "insert": False, "asked": False}
    if applied == "replaces":
        if not new_id:
            raise ValueError("a replace names the new row")
        close_row(conn, old_id, new_id, _said(conn, new_id))
    return {"label": applied, "log": logged, "insert": applied != "unrelated", "asked": False, "both_current": applied == "refines"}


def _said(conn, row_id: str) -> str:
    for row in current(conn):
        if row["id"] == row_id:
            return row["said_at"]
    raise LookupError(row_id)


def sweep(conn, studio: Path, needle: str, replacement: str, ledger_id: str, said_at: str) -> dict:
    found = []
    for folder in PLACES:
        root = studio / folder
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or needle not in path.read_text(errors="ignore"):
                continue
            path.write_text(path.read_text(errors="ignore").replace(needle, f"{replacement} ({ledger_id})"))
            found.append(str(path.relative_to(studio)))
    for row in hits(conn, needle):
        archive(conn, row["id"])
        found.append(row["id"])
    case_id = "sweep" + ids.new_id().replace("-", "")[:12]
    case_path = studio / "evals" / "cases" / "proposed" / f"{case_id}.yaml"
    case_path.parent.mkdir(parents=True, exist_ok=True)
    case_path.write_text(f"description: {case_id}\nexpect: {replacement}\n")
    insert_complaint(conn, ids.new_id(), f"{needle} -> {replacement}", said_at)
    return {"hits": found, "case_id": case_id, "fixed": len(found)}


def close_sweep(conn, ledger_id: str, found: int, fixed: int, case_id: str, now: str) -> None:
    if fixed < found:
        raise ValueError("a sweep stays open while a hit is open")
    insert_correction(conn, ids.new_id(), ledger_id, found, fixed, case_id, now)


def replay(conn, question: str) -> str:
    rows = [row for row in current(conn) if row["topic"] == "models.order"]
    if not rows:
        raise LookupError(question)
    return rows[-1]["statement"]
