"""A plan is final only with three causes, each with a detect and a fix."""


class PremortemError(ValueError):
    """The plan is not final."""


def finalize(plan: dict) -> dict:
    rows = plan.get("premortem") or []
    if len(rows) < 3 or any(not row.get("cause") or not row.get("detect") or not row.get("fix") for row in rows):
        raise PremortemError("not final")
    plan["final"] = True
    plan["plan_b"] = rows[0]["fix"]
    plan["buffer"] = rows[0]["cause"]
    return plan
