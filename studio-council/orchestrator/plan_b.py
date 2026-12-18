"""Plan B switch and the cannot_build rule, driven by the brake loop."""

from orchestrator.brakes import fresh, on_result


class PlanError(ValueError):
    """A plan broke the Plan B rule."""


def require_plan_b(plan: dict) -> None:
    if not plan.get("plan_b") and not str(plan.get("no_plan_b_reason", "")).strip():
        raise PlanError("plan needs plan_b or no_plan_b_reason")


def cannot_build_allowed(failed_plans: int, stop_right: bool = False, cap_hit: bool = False) -> bool:
    return failed_plans >= 2 or stop_right or cap_hit


def run_plans(events: list[str]) -> dict:
    """Identical Plan A failures are stuck and switch to Plan B before any escalation row."""
    state = fresh(has_plan_b=True)
    for event in events:
        if event == "pass":
            return {
                "plan": state["plan"],
                "escalations": state["escalations"],
                "passed": True,
                "attempt": state["attempt"],
            }
        signature = "plan-a" if state["plan"] == "A" else f"plan-b-{state['attempt']}"
        on_result(
            state,
            signature=signature,
            committed=True,
            root_cause=f"{state['plan']}:{signature}:{state['attempt']}",
        )
    return {
        "plan": state["plan"],
        "escalations": state["escalations"],
        "passed": False,
        "attempt": state["attempt"],
    }
