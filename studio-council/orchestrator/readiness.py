"""Read a restore log from disk and store the line that failed."""

from pathlib import Path

from orchestrator.db.release_store import log_readiness


def record(conn, log_path: Path, at: str) -> list[str]:
    text = log_path.read_text()
    failed = [line for line in text.splitlines() if line.startswith("restore failed")]
    if not failed:
        log_readiness(conn, "restore ok", 1, at)
        return []
    for line in failed:
        log_readiness(conn, line, 0, at)
    return failed
