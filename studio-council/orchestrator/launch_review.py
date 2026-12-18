"""Each launch-readiness line is a check the code runs."""

from orchestrator.db.unit import copy_db, ping_db, open_db


def billing_replay(app: dict) -> bool:
    return app.get("billing_replay") == "replayed"


def abuse_path(app: dict) -> bool:
    return app.get("abuse_path") == "refused"


def spend_alarm(app: dict) -> bool:
    return app.get("spend_alarm") == "armed"


def backup_restored(app: dict) -> bool:
    return bool(app.get("backup_restored"))


CHECKS = (
    ("billing_replay", billing_replay),
    ("abuse_path", abuse_path),
    ("spend_alarm", spend_alarm),
    ("backup_restored", backup_restored),
)


def run(app: dict) -> dict:
    failed = [name for name, check in CHECKS if not check(app)]
    return {"lines": [name for name, _check in CHECKS], "failed": failed, "ok": not failed}


def restore_backup(source, dest) -> None:
    copy_db(source, dest)
    conn = open_db(dest)
    try:
        ping_db(conn)
    finally:
        conn.close()
