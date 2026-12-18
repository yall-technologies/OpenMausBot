"""Load the many-target phrases and the set each one names."""

from orchestrator.db.list_term_targets import list_term_targets


def load_sets(conn) -> dict[str, set[str]]:
    grouped: dict[str, set[str]] = {}
    for heard, target in list_term_targets(conn):
        grouped.setdefault(heard, set()).add(target)
    return grouped
