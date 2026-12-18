"""One job: refuse a Postgres migration that does not set lock_timeout."""


def check(text: str) -> None:
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != "set lock_timeout = '5s';":
        raise ValueError("a migration must start with set lock_timeout = '5s'")
