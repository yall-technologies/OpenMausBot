"""Each launch-readiness line runs a check against the database or a backup."""

from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.part2_store import charge_payment, payment_total
from orchestrator.db.unit import copy_db, open_db, ping_db


def billing_replay(conn) -> bool:
    key = new_id()
    first = charge_payment(conn, new_id(), "readiness", key, 5, "failed")
    second = charge_payment(conn, new_id(), "readiness", key, 5, "failed")
    return first["id"] == second["id"] and first["amount"] == 5 and second["state"] == "failed"


def abuse_path(conn) -> bool:
    try:
        charge_payment(conn, new_id(), "stranger", new_id(), -1, "failed")
    except ValueError:
        return True
    return False


def spend_alarm(conn, limit: int = 1) -> bool:
    return payment_total(conn) > limit


def backup_restored(source: Path, dest: Path) -> bool:
    if not source.is_file():
        return False
    try:
        copy_db(source, dest)
        conn = open_db(dest)
        try:
            ping_db(conn)
        finally:
            conn.close()
    except Exception:
        return False
    return True


CHECKS = (
    ("billing_replay", billing_replay),
    ("abuse_path", abuse_path),
    ("spend_alarm", spend_alarm),
    ("backup_restored", backup_restored),
)


def run(conn, backup: Path | None, restored: Path) -> dict:
    failed = []
    if not billing_replay(conn):
        failed.append("billing_replay")
    if not abuse_path(conn):
        failed.append("abuse_path")
    if not spend_alarm(conn):
        failed.append("spend_alarm")
    if backup is None or not backup_restored(backup, restored):
        failed.append("backup_restored")
    return {"lines": [name for name, _check in CHECKS], "failed": failed, "ok": not failed}


def restore_backup(source, dest) -> None:
    copy_db(source, dest)
    conn = open_db(dest)
    try:
        ping_db(conn)
    finally:
        conn.close()
