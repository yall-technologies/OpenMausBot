"""Two bad probes in a hundred spend the budget. A fix still merges. An override is logged."""

from orchestrator.db.release_store import log_override

OPEN = {"fix", "incident", "security"}


def budget_spent(results: list[bool]) -> bool:
    if len(results) != 100:
        raise ValueError("the budget is counted on 100 probes")
    return sum(1 for bad in results if bad) >= 2


def allow_merge(conn, spent: bool, kind: str, override_words: str | None, at: str) -> bool:
    if not spent or kind in OPEN:
        return True
    if override_words:
        log_override(conn, kind, override_words, at)
        return True
    return False
