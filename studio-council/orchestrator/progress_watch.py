"""Watch a running job from its rows. Three identical failures start a fresh attempt."""

from orchestrator.db.desk_io import read_progress
from orchestrator.db.ids import new_id
from orchestrator.db.insert_progress_mark import insert_progress_mark
from orchestrator.db.running_steps import running_steps

INTERRUPT = "Act now: run the smallest thing that could fail."


def desk_answers(conn, council: str) -> list[dict]:
    return read_progress(conn, council)


def brief_with_timebox(brief: dict, past_minutes: list[int]) -> dict:
    carried = dict(brief)
    carried["timebox_minutes"] = past_minutes[-1] if past_minutes else 30
    if not isinstance(carried["timebox_minutes"], int) or carried["timebox_minutes"] < 1:
        raise ValueError("a brief carries a timebox in minutes")
    return carried


def watch(conn, item_id: str, *, timebox: int, elapsed: int, artifacts: list, calls: list, marked_at: str) -> dict:
    open_steps = running_steps(conn, item_id)
    result = {"running": bool(open_steps), "halt": False, "fresh": False, "line": None, "timebox": timebox}
    if elapsed * 3 >= timebox and not artifacts:
        _mark(conn, item_id, "interrupt", INTERRUPT, marked_at)
        result["line"] = INTERRUPT
    if elapsed * 2 >= timebox:
        body = "on track" if artifacts else "not on track"
        _mark(conn, item_id, "checkpoint", body, marked_at)
        result["checkpoint"] = body
    if _repeated(calls):
        _mark(conn, item_id, "fresh", "same failure three times", marked_at)
        result["fresh"] = True
        result["ended"] = True
        return result
    if elapsed >= timebox:
        report = {"shipped": list(artifacts), "failed": list(calls), "next": "new timebox"}
        _mark(conn, item_id, "expiry", "new timebox", marked_at)
        result["report"] = report
        result["timebox"] = timebox
        result["halt"] = False
    result["ended"] = False
    return result


def plan_lines(text: str) -> None:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) > 10:
        raise ValueError("a plan is at most ten lines")


def tick_plan(test_id: str | None, passed: bool) -> None:
    if not test_id or not passed:
        raise ValueError("a tick needs the id of a passed test")


def _repeated(calls: list) -> bool:
    if len(calls) < 3:
        return False
    last = calls[-3:]
    return last[0] == last[1] == last[2]


def _mark(conn, item_id: str, kind: str, body: str, marked_at: str) -> None:
    insert_progress_mark(conn, new_id(), item_id, kind, body, marked_at)
