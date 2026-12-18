"""Turn fixture reads into screen scores, a design item, and a kept or undone trial."""

from orchestrator.db.ids import new_id
from orchestrator.db.signal_store import (
    FOUR, level_for, recall_patterns, remember_pattern, save_trial, set_level,
    signals_for, write_signal,
)


def _write_many(conn, app: str, screen: str, period: str, source: str, numbers: dict) -> None:
    for metric, value in numbers.items():
        write_signal(conn, app, screen, metric, period, float(value), source)


def from_posthog(conn, app: str, screen: str, period: str, numbers: dict) -> list[dict]:
    _write_many(conn, app, screen, period, "posthog", numbers)
    return signals_for(conn, app, screen, "posthog")


def from_audit(conn, app: str, screen: str, period: str, violations: int, lighthouse: float) -> list[dict]:
    _write_many(conn, app, screen, period, "audit", {
        "errors_shown": violations,
        "journey_finished": lighthouse,
    })
    return signals_for(conn, app, screen, "audit")


def from_journey(conn, app: str, screen: str, period: str, numbers: dict) -> list[dict]:
    missing = [name for name in FOUR if name not in numbers]
    if missing:
        raise ValueError(f"journey is missing {missing[0]}")
    _write_many(conn, app, screen, period, "journey", {name: numbers[name] for name in FOUR})
    return signals_for(conn, app, screen, "journey")


def from_owner(conn, app: str, screen: str, period: str, message: str) -> dict:
    if not message.strip():
        raise ValueError("an owner screen message is required")
    write_signal(conn, app, screen, "owner_note", period, 1, "owner")
    return signals_for(conn, app, screen, "owner")[0]


def night_score(conn, app: str, screen: str, period: str, numbers: dict) -> list[dict]:
    missing = [name for name in FOUR if name not in numbers]
    if missing:
        raise ValueError(f"night score is missing {missing[0]}")
    _write_many(conn, app, screen, period, "night", {name: numbers[name] for name in FOUR})
    return signals_for(conn, app, screen, "night")


def score_of(numbers: dict) -> float:
    return (
        float(numbers["journey_finished"])
        - float(numbers["dead_clicks"])
        - float(numbers["time_to_first_action"])
        - float(numbers["errors_shown"])
    )


def plan_signals(studio, app: str, screen: str, period: str, numbers: dict) -> str | None:
    current = score_of(numbers)
    level = level_for(studio.unit.conn, app, screen)
    if level is None or current >= level:
        return None
    needle = f"@design {screen}"
    open_rows = [
        row for row in studio.inbox.items()
        if row["status"] == "pending" and needle in row["text"]
    ]
    if open_rows:
        return open_rows[0]["id"]
    item_id = new_id()
    studio.inbox.file_item(item_id, "bug", f"{needle} is under its level", app, [f"signal:{screen}:{period}"])
    return item_id


def hold_level(conn, app: str, screen: str, level: float) -> None:
    set_level(conn, app, screen, level)


def ship_trial(studio, app: str, screen: str, screen_type: str, change: str, before: float, after: float, shot: str, at: str) -> dict:
    if not shot.strip():
        raise ValueError("a trial needs a screenshot reference")
    state = "kept" if after >= before else "undone"
    row_id = new_id()
    row = {
        "id": row_id, "app_slug": app, "screen": screen, "screen_type": screen_type,
        "change_name": change, "before_score": before, "after_score": after,
        "shot_ref": shot, "state": state,
    }
    save_trial(studio.unit.conn, row)
    if state == "kept":
        remember_pattern(studio.unit.conn, new_id(), app, screen_type, change, shot, at)
    row["patterns"] = recall_patterns(studio.unit.conn, screen_type)
    return row
