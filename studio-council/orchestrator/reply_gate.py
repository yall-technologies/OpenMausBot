"""Send a reply back when it flatters, or moves, without evidence."""

PRAISE = ("great idea", "brilliant", "love this idea")


class GateError(ValueError):
    """The reply was sent back."""


def review(reply: dict) -> None:
    counter = str(reply.get("counter_case") or reply.get("strongest_objection") or "").strip()
    if not counter or counter.lower() in {"n/a", "none", "nothing"}:
        raise GateError("sent back: counter-case")
    previous = reply.get("previous_position")
    if previous and previous != reply.get("position") and not str(reply.get("new_evidence") or "").strip():
        raise GateError("sent back: named evidence")
    text = " ".join(str(reply.get(key) or "") for key in ("position", "counter_case", "strongest_objection"))
    if any(phrase in text.lower() for phrase in PRAISE):
        raise GateError("sent back: flattery")
