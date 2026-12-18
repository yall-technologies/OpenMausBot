"""P50 and P90 for one task kind."""


def estimate(kind: str, table: dict[str, dict]) -> tuple[float, float]:
    row = table[kind]
    return float(row["p50_min"]), float(row["p90_min"])
