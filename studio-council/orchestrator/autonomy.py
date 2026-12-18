"""One trust ladder. The gates stay the same at every level."""

GATES = ("council", "gates", "locked_tests", "step_11")


class AutonomyError(ValueError):
    """The ladder refused the move."""


def gates_at(level: int) -> tuple[str, ...]:
    if level not in (1, 2, 3):
        raise AutonomyError("level")
    return GATES


def must_check(level: int, index: int) -> bool:
    if level == 1:
        return True
    if level == 2:
        return index % 3 == 0
    return index % 10 == 0


def record(level: int, clean_streak: int, failures: int, failed: bool) -> dict:
    if failed and failures + 1 >= 2 and clean_streak + failures < 5:
        return {"level": 1, "archived": True, "report": "two failures in the first 5"}
    if failed:
        if level == 3:
            return {"level": 2, "archived": False, "report": ""}
        return {"level": 1, "archived": False, "report": ""}
    streak = clean_streak + 1
    if level == 1 and streak >= 5:
        return {"level": 2, "archived": False, "report": ""}
    if level == 2 and streak >= 10:
        return {"level": 3, "archived": False, "report": ""}
    return {"level": level, "archived": False, "report": ""}
