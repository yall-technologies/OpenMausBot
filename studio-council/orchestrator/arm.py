"""Outside-user arming. A family account stays off. A new account waits for the collector."""

from datetime import datetime
from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.wave7_store import (
    account, add_alert, alerts, arm_state, fail_arm, open_account, set_arm, set_collector,
)


def open_user(conn, kind: str) -> dict:
    row_id = open_account(conn, kind)
    return {"id": row_id, **account(conn, row_id), "rows": arm_state(conn, row_id)}


def start_collector(studio, account_id: str, at: str) -> dict:
    with studio.unit.transaction():
        set_collector(studio.unit.conn, account_id, "running")
        set_arm(studio.unit.conn, account_id, "live")
        studio.inbox.post(new_id(), "owner", "outside users are live", "arm", at, None)
    return {"rows": arm_state(studio.unit.conn, account_id)}


def fail_check(conn, account_id: str, name: str) -> dict:
    fail_arm(conn, account_id, name)
    return {"rows": arm_state(conn, account_id)}


def heartbeat_alert(conn, stamp: Path, now: datetime, minutes: int = 10) -> bool:
    if not stamp.is_file():
        add_alert(conn, "heartbeat", "stopped", now.isoformat(timespec="seconds"))
        return True
    seen = datetime.fromisoformat(stamp.read_text().strip())
    if (now - seen).total_seconds() >= minutes * 60:
        add_alert(conn, "heartbeat", "stale", now.isoformat(timespec="seconds"))
        return True
    return False


def alert_rows(conn) -> list[dict]:
    return alerts(conn)


ARMED = ("N-13", "N-14", "N-22")


def on_signup(rows: list[dict], account_id: str) -> dict:
    updated = []
    for row in rows:
        copy = dict(row)
        if copy["id"] in ARMED:
            copy["status"] = "live"
            copy["armed_state"] = "live"
        updated.append(copy)
    others = [row["id"] for row in rows if row.get("arm") and row["id"] not in ARMED]
    return {
        "rows": updated,
        "line": f"{account_id} signed up. N-13, N-14 and N-22 are live.",
        "others": others,
    }
