"""One job: list current ledger rows that nothing in the studio points at."""

from pathlib import Path

from orchestrator.db import mining_io

KINDS = {"decision", "principle", "correction", "ask"}
SCAN = ("control", "evals", "tests", "docs")


PHRASE = "is everything in there"


def audit(conn, studio: Path, now: str, phrase: str | None = None) -> dict:
    if phrase is not None and phrase != PHRASE:
        raise ValueError("that phrase does not run the audit")
    from orchestrator.db.ids import new_id
    from orchestrator.db.link_io import traces, write_trace
    from orchestrator.db.mining_io import obligations
    missing = unlinked(conn, studio)
    written = []
    for row in obligations(conn):
        if row["id"] in missing or row["id"] in traces(conn):
            continue
        write_trace(conn, new_id(), row["id"], "audit", now)
        written.append(row["id"])
    return {"missing": missing, "traced": written, "line": f"ledger-audit {len(missing)}"}


def unlinked(conn, studio: Path) -> list[str]:
    missing = []
    for row in mining_io.obligations(conn):
        if row["kind"] not in KINDS:
            continue
        if mining_io.item_mentions(conn, row["id"]) or _in_files(studio, row["id"]):
            continue
        missing.append(row["id"])
    return missing


def _in_files(studio: Path, needle: str) -> bool:
    if not studio.is_dir():
        return False
    for folder in SCAN:
        root = studio / folder
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.is_file() and needle in path.read_text(errors="ignore"):
                return True
    return False
