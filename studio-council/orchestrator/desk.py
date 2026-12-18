"""Answer from a stored row, or send a choice to the council."""

import re


class DeskError(ValueError):
    """The reply gate stopped a wrong desk answer."""


def desk_answer(question: str, rows: list[dict]) -> dict:
    if re.search(r"or", question, re.I):
        return {"council": True, "quoted": ""}
    hits = [row for row in rows if row["token"].lower() in question.lower()]
    if len(hits) != 1:
        return {"council": True, "quoted": ""}
    return {"council": False, "quoted": hits[0]["body"], "id": hits[0]["id"]}


def gate_quote(quoted: str, wrong: set[str]) -> None:
    if quoted in wrong:
        raise DeskError("stopped")
