"""One loop: report a hands bot whose tools drifted, and stop a repeated failure."""

from orchestrator.loop_guard import observe


def extra_tools(expected: list[str], live: list[str]) -> list[str]:
    allowed = set(expected)
    return [tool for tool in live if tool not in allowed]


def drift_status(code: int) -> str:
    if code == 6:
        return "drift"
    if code == 0:
        return "clean"
    raise ValueError(f"team apply --check exit {code}")


def one_loop(team: dict, live: dict, failures: dict) -> dict:
    reports = []
    actions = {}
    for bot, expected in team.items():
        added = extra_tools(expected, live.get(bot, expected))
        if added:
            reports.append(f"{bot} has extra tool {added[0]}")
        actions[bot] = observe(bot, failures.get(bot, 0), daemon_started=True)
    return {"reports": reports, "actions": actions}
