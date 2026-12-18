"""Incident first, then a spent budget, then retention, then the first ten."""

LEVEL = {
    "incident": 1,
    "stop": 1,
    "budget": 2,
    "retention": 3,
    "first-ten": 4,
    "traffic": 5,
    "flow": 5,
    "polish": 6,
}


class PriorityError(ValueError):
    """The date report did not name two scope cuts."""


def order(items: list[dict]) -> list[dict]:
    return sorted(items, key=lambda item: (LEVEL[item["kind"]], -item.get("score", 0)))


def unmet_date(cuts: list[dict]) -> str:
    chosen = [cut["name"] for cut in cuts if cut["kind"] != "check"][:2]
    if len(chosen) < 2:
        raise PriorityError("two scope cuts")
    return f"Cut {chosen[0]} and {chosen[1]}."
