"""Heal loop and stuck detectors."""

from orchestrator.guardrails import find_defect

FIXERS = ("npm run lint -- --fix", "formatter", "knip --fix")
TIMEOUT_EXIT = 4
QUESTION_EXIT = 3


def fresh(has_plan_b: bool = False) -> dict:
    return {
        "attempt": 0,
        "plan": "A",
        "has_plan_b": has_plan_b,
        "escalated": False,
        "escalations": 0,
        "interrupted": False,
        "action": None,
        "signatures": [],
        "root_causes": [],
        "diffs": [],
        "model_rung": 0,
        "heals_left": 4,
        "question_to": None,
        "parked": False,
        "owner_told": False,
    }


def _escalate(state: dict) -> dict:
    if state["plan"] == "A" and state["has_plan_b"]:
        state["plan"] = "B"
        state["attempt"] = 0
        state["heals_left"] = 2
        state["model_rung"] = 9
        state["action"] = "plan_b"
        state["signatures"] = []
        return state
    state["escalated"] = True
    state["escalations"] += 1
    state["action"] = "andy"
    return state


def on_result(state: dict, *, signature: str = "", lint_only: bool = False, passed_on_rerun: bool = False, exit_code: int = 1, committed: bool = True, diff_hash: str = "", root_cause: str = "", minutes: int = 0, output: str = "") -> dict:
    defect = find_defect(output)
    if defect:
        state["action"] = "guardrail"
        state["signatures"].append(defect)
        state["root_causes"].append(defect)
        state["attempt"] = min(4, state["attempt"] + 1)
        return state
    if lint_only:
        state["action"] = "fixers"
        state["attempt"] = 0
        return state
    if passed_on_rerun:
        state["action"] = "rerun"
        state["attempt"] = 0
        return state
    if exit_code == TIMEOUT_EXIT or minutes >= 45:
        state["interrupted"] = True
        state["action"] = "interrupt --tree"
        state["attempt"] = min(4, state["attempt"] + 1)
        return state
    if exit_code == QUESTION_EXIT:
        state["question_to"] = "andy"
        state["action"] = "ask_andy"
        return state
    state["signatures"].append(signature)
    state["root_causes"].append(root_cause)
    state["attempt"] = min(4, state["attempt"] + 1)
    repeated = len(state["signatures"]) >= 2 and state["signatures"][-1] == state["signatures"][-2]
    same_diff = bool(diff_hash) and diff_hash in state.get("diffs", [])
    state.setdefault("diffs", [])
    if diff_hash:
        state["diffs"].append(diff_hash)
    same_cause = len(state["root_causes"]) >= 2 and state["root_causes"][-1] and state["root_causes"][-1] == state["root_causes"][-2]
    if repeated or same_diff or not committed or same_cause:
        return _escalate(state)
    if state["attempt"] >= 4 or state["heals_left"] <= 0:
        return _escalate(state)
    state["heals_left"] -= 1
    state["action"] = "heal"
    if state["attempt"] >= 2:
        state["model_rung"] = min(state["model_rung"] + 1, 9)
    return state


def proxy_down(state: dict, hours: float) -> dict:
    state["parked"] = True
    state["action"] = "retry 15m"
    state["owner_told"] = hours >= 6
    return state
