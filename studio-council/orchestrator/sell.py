"""One job: sell by price and refuse an agent-only close before ten Owner closes."""

TALKED = ("stages", "lost-deal tags", "three questions")


def plan(price) -> dict:
    if price == "UNKNOWN":
        return {"outreach": False, "demo": False, "stages": []}
    amount = int(price)
    if amount >= 10000:
        return {"outreach": True, "demo": True, "stages": list(TALKED)}
    return {"outreach": False, "demo": False, "stages": []}


def agent_close(owner_attended: int) -> None:
    if owner_attended < 10:
        raise RuntimeError("an agent closes only after ten Owner-attended closes")


def promises_map(promises: list[str], registry: dict[str, str]) -> None:
    for promise in promises:
        state = registry.get(promise)
        if state not in ("shipped", "planned"):
            raise ValueError("promise does not map to a shipped or planned feature")


def outreach(template_approved_by: str, unsubscribe: bool) -> None:
    if template_approved_by != "@growth" or not unsubscribe:
        raise RuntimeError("no outreach without a template approved by @growth and an unsubscribe")
