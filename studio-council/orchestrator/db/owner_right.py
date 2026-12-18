"""Read the 7-day and 30-day owner-right ratios from the view."""

import sqlite3
from datetime import datetime, timedelta


def windows(conn: sqlite3.Connection, now: str) -> dict:
    found = {}
    moment = datetime.fromisoformat(now)
    for days in (7, 30):
        start = (moment - timedelta(days=days)).isoformat()
        rows = conn.execute(
            "SELECT weight FROM v_owner_right WHERE created_at >= ?",
            (start,),
        ).fetchall()
        weights = [row[0] for row in rows]
        total = len(weights)
        full = sum(1 for weight in weights if weight == 1.0)
        found[str(days)] = {
            "right_share": 0 if not total else full / total,
            "right_with_half": 0 if not total else sum(weights) / total,
        }
    return found
