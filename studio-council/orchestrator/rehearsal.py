"""Failure rehearsal on a copy, using the same restore the readiness check uses."""

import shutil
import time
from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.db.part2_store import charge_payment, mark_payment_recovered, save_time
from orchestrator.launch_review import restore_backup


def _timed(kind: str, conn, work) -> float:
    started = time.perf_counter()
    work()
    seconds = time.perf_counter() - started
    save_time(conn, kind, seconds)
    return seconds


def drop_and_restore(conn, live: Path, backup: Path, copy: Path) -> float:
    def work():
        if copy.exists():
            copy.unlink()
        restore_backup(backup, copy)
    return _timed("database", conn, work)


def recover_payment(conn, account: str) -> dict:
    key = new_id()
    amount = 20

    def work():
        first = charge_payment(conn, new_id(), account, key, amount, "failed")
        again = charge_payment(conn, new_id(), account, key, amount, "failed")
        if again["id"] != first["id"] or again["amount"] != amount or again["state"] != "failed":
            raise ValueError("a retry must not create a second charge")
        mark_payment_recovered(conn, key)

    seconds = _timed("payment", conn, work)
    row = mark_payment_recovered(conn, key)
    return {"seconds": seconds, "state": row["state"], "amount": row["amount"], "key": key}


def roll_back_deploy(conn, live: Path, previous: Path) -> float:
    def work():
        live.write_text("bad deploy\n")
        shutil.copy(previous, live)
    return _timed("deploy", conn, work)
