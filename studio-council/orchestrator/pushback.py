"""Council reply checks."""

BOILER = {"n/a", "none", "nothing", "tbd", "na"}
FIELDS = (
    "used_memory", "cites", "refs", "position", "evidence",
    "strongest_objection", "would_change_my_mind",
)


class PushError(ValueError):
    """A reply or a gate was refused."""


HANDS = {"eng-exec", "qa-exec", "ops-exec", "hands"}


def validate_reply(reply: dict, role: str = "") -> None:
    if role in HANDS:
        raise PushError("hands do not review")
    for key in FIELDS:
        value = reply.get(key)
        if value is None or value == "" or value == []:
            raise PushError(f"empty {key}")
        if isinstance(value, str) and value.strip().lower() in BOILER:
            raise PushError(f"boilerplate {key}")
    evidence = reply["evidence"]
    if not isinstance(evidence, list) or any(
        not isinstance(item, dict) or not str(item.get("source", "")).strip() for item in evidence
    ):
        raise PushError("evidence needs a source")
