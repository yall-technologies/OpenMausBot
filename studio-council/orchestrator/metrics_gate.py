"""One job: refuse a report number whose node is missing one of the five fields."""

FIELDS = ("definition", "data_source", "update_rhythm", "owner", "range")


def allow(node: dict) -> None:
    missing = [field for field in FIELDS if not node.get(field)]
    if missing:
        raise ValueError("number is missing " + ", ".join(missing))
