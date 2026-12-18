"""One job: refuse the old ownership words on a new table."""

RETIRED = ("member", "group", "shared_read")


def check(ownership: str) -> None:
    if ownership in RETIRED:
        raise ValueError("new tables use tenant_id, not " + ownership)
