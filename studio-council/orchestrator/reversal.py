"""A rejected reversal holds its reason or names the evidence."""


def answer(rejected: bool, reason: str, evidence: str) -> dict:
    if not rejected:
        return {"held": False, "reason": reason, "evidence": evidence}
    if not reason and not evidence:
        raise ValueError("a rejected reversal holds its position or names the evidence")
    return {"held": True, "reason": reason, "evidence": evidence}
