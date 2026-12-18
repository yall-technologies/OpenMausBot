"""One job: list current ledger rows that nothing in the studio points at."""

from pathlib import Path

from orchestrator.db import mining_io

KINDS = {"decision", "principle", "correction", "ask"}
SCAN = ("control", "evals", "tests", "docs")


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
