"""Set a recall outcome from rules after the milestone closes. No model call."""


def judge(used: bool, passed: bool, memory_would_fix: bool) -> str:
    if passed and used:
        return "hit"
    if passed and not used:
        return "unused"
    if memory_would_fix:
        return "miss"
    return "gap"
