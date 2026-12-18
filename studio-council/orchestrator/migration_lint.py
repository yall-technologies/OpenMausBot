"""One job: refuse a Postgres migration that does not set lock_timeout."""


def check(text: str) -> None:
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != "set lock_timeout = '5s';":
        raise ValueError("a migration must start with set lock_timeout = '5s'")


def check_lock(text: str) -> None:
    lowered = text.lower()
    if "lock table" in lowered or "access exclusive" in lowered:
        raise ValueError("a lock-heavy migration is refused")


def check_index(text: str, live: bool) -> None:
    lowered = text.lower()
    if live and "create index" in lowered and "concurrently" not in lowered:
        raise ValueError("an index on a live table is built concurrently")


def check_split(text: str) -> None:
    lowered = text.lower()
    if "drop column" in lowered and "add column" in lowered:
        raise ValueError("a breaking change is split into add, backfill, switch, remove")
