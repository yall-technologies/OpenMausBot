"""A finish far past P90 asks for a new forecast."""

from datetime import datetime, timezone

from orchestrator.db.forecast_io import insert_forecast
from orchestrator.db.tx import transaction


def on_finish(conn, workspace: str, task_id: str, minutes: float, p90: float, now=None) -> dict:
    if p90 <= 0:
        raise ValueError("p90 must be positive")
    if minutes <= 3 * p90:
        return {"reforecast": False, "task_id": task_id}
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with transaction(conn):
        row_id = insert_forecast(
            conn, workspace,
            {"p50": p90, "p80": minutes, "p90": minutes},
            [task_id], 0, 0, [], stamp,
        )
    return {"reforecast": True, "task_id": task_id, "forecast_id": row_id, "made_at": stamp}
