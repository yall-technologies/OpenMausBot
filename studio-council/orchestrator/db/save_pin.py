"""Save the router's pin for one cell. A null model means the cell is not pinned."""

import sqlite3


def save_pin(conn: sqlite3.Connection, task_kind: str, size: str, risk: str, model: str | None, explore: str) -> None:
    if explore not in {"1/5", "1/10"}:
        raise ValueError(explore)
    if size not in {"S", "M", "L", "any"} or risk not in {"low", "medium", "high"}:
        raise ValueError("pin cell is not a route cell")
    if not task_kind:
        raise ValueError("pin needs a task kind")
    conn.execute(
        "INSERT INTO route_pins (task_kind, size, risk, model, explore) VALUES (?, ?, ?, ?, ?) ON CONFLICT (task_kind, size, risk) DO UPDATE SET model = excluded.model, explore = excluded.explore",
        (task_kind, size, risk, model, explore),
    )
