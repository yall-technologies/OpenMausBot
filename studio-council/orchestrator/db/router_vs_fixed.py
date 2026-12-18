"""Read the router-against-fixed view."""

import sqlite3

from orchestrator.db.cell import cell


def rows(conn: sqlite3.Connection) -> list[dict]:
    found = conn.execute(
        "SELECT model, turns, passed_first, cost FROM v_router_vs_fixed ORDER BY model"
    ).fetchall()
    return [
        {
            "model": cell(row, "model", 0),
            "turns": cell(row, "turns", 1),
            "passed_first": cell(row, "passed_first", 2),
            "cost": cell(row, "cost", 3),
        }
        for row in found
    ]
