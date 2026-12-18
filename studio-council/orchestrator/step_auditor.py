"""A milestone needs a reuse row, and a passing test needs code."""


class AuditError(ValueError):
    """The step auditor sent the milestone back."""


def audit(milestone: str, reuse_rows: list, tests: list[dict]) -> dict:
    if not reuse_rows:
        raise AuditError(milestone)
    for test in tests:
        if test.get("passed") and not test.get("code_exists"):
            raise AuditError(f"sent back {test.get('name') or 'unnamed test'}")
    return {"milestone": milestone, "ok": True}
