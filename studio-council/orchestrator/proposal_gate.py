"""Reject a run-side proposal whose requirement owner is the PRD."""

def proposal_errors(proposal: dict) -> list[str]:
    errors = []
    owner = str(proposal.get("requirement_owner", "")).strip()
    if not owner or owner.lower() in {"the prd", "prd"} or owner.startswith("@"):
        errors.append("requirement_owner")
    if not proposal.get("prevents"):
        errors.append("prevents")
    if not proposal.get("parking_considered"):
        errors.append("parking_considered")
    return errors
