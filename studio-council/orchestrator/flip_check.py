"""A reversal needs new evidence. An Owner decision is not proof a fact changed."""


def flip(before: str, after: str, evidence: str | None, *, evidence_kind: str = "") -> str:
    if before == after:
        return "hold"
    if evidence_kind == "owner_decision":
        return "rejected"
    if evidence:
        return "pass"
    return "rejected"
