"""Round caps, inspector rulings, the Max plan card, and lane forecasts."""


def run_rounds(step, max_rounds: int = 3) -> list:
    cap = 3 if max_rounds > 3 else max_rounds
    if cap < 1:
        raise ValueError("max_rounds is 3")
    return [step(number) for number in range(1, cap + 1)]


def inspect(calls: list[dict]) -> str:
    if len(calls) != 4:
        raise ValueError("the inspector turn is 4 calls")
    verdict = "pass"
    for call in calls:
        if call["verdict"] == "fail":
            verdict = "fail"
        elif call["verdict"] == "pass" and verdict != "fail":
            verdict = "pass"
    return verdict


def max_plan(reports: list[dict]) -> dict | None:
    last = reports[-3:]
    if len(last) < 3 or any(row["factor"] != "waiting line" for row in last):
        return None
    return {"card": "Max plan", "wait": last[-1]["wait"]}


def lane_forecast(tasks: int, slots: int) -> dict:
    if slots < 1:
        raise ValueError("plan_slots must be at least 1")
    return {
        "tasks": tasks,
        "slots": slots,
        "days": tasks / slots,
        "limit": "lanes, not planning, decide whether a date of that size is reachable",
    }
