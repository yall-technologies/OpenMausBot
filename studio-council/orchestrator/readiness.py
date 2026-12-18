"""Launch readiness names the backup line that did not restore."""

from orchestrator.db.release_store import log_readiness


def failed_lines(log: str) -> list[str]:
    return [line for line in log.splitlines() if line.startswith("restore failed")]


def record(conn, log: str, at: str) -> list[str]:
    failed = failed_lines(log)
    if not failed:
        log_readiness(conn, "restore ok", 1, at)
        return []
    for line in failed:
        log_readiness(conn, line, 0, at)
    return failed
