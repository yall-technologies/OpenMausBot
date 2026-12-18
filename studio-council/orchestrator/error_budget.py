"""The last hundred probe exits spend the budget. A fix still merges. An override is logged."""

from orchestrator.db.release_store import add_samples, log_override, recent_samples

OPEN = {"fix", "incident", "security"}


def record_probes(conn, codes: list[int], at: str) -> None:
    add_samples(conn, codes, at)


def budget_spent(conn) -> bool:
    codes = recent_samples(conn, 100)
    if len(codes) < 100:
        return False
    return sum(1 for code in codes if code != 0) >= 2


def allow_merge(conn, kind: str, override_words: str | None, at: str) -> bool:
    if not budget_spent(conn) or kind in OPEN:
        return True
    if override_words:
        log_override(conn, kind, override_words, at)
        return True
    return False


def used_share(probes: list[dict], allowance: int) -> float:
    if allowance <= 0:
        raise ValueError("allowance")
    bad = sum(1 for probe in probes if not probe["ok"])
    return bad / allowance


def spent(share: float) -> bool:
    return share >= 1
