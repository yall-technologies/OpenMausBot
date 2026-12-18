"""Learn a procedure step when an escalation closes with add_step."""


def learn(procedure: dict, change: str, step: str) -> dict:
    version = int(procedure["version"])
    steps = list(procedure["steps"])
    if change == "add_step":
        steps.append(step)
        version += 1
    return {"kind": procedure["kind"], "version": version, "steps": steps, "uses": 0, "heals_before": procedure.get("heals_before", 0), "heals_after": []}


def brief_includes(procedure: dict, text: str) -> bool:
    return all(step in text for step in procedure["steps"])


def auditor_miss(procedure: dict, followed: list[str]) -> str | None:
    for step in procedure["steps"]:
        if step not in followed:
            return step
    return None


def probation_flag(heals_before: list[int], heals_after: list[int]) -> bool:
    if len(heals_after) < 5:
        return False
    before = sum(heals_before[-5:]) / max(len(heals_before[-5:]), 1)
    after = sum(heals_after[:5]) / 5
    return after > before
