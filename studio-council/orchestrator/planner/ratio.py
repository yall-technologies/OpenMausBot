"""Scale a forecast after five finished plans of that kind."""

from orchestrator.db.promise_io import ratios


def next_forecast(conn, kind: str, p50: float, p80: float) -> dict:
    rows = ratios(conn, kind)
    if len(rows) < 5:
        return {"promise": p80, "scaled": False, "ratio": 1.0}
    factor = sum(row["actual"] / row["first_forecast"] for row in rows) / len(rows)
    return {"promise": p50 * factor, "scaled": True, "ratio": factor}
