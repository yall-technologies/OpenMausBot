"""Failure rehearsal on a copy, using the same restore the readiness check uses."""

import shutil
import time
from pathlib import Path

from orchestrator.db.part2_store import save_time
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


def recover_payment(conn, ledger: list[str]) -> float:
    def work():
        ledger.append("failed")
        ledger.append("recovered")
    return _timed("payment", conn, work)


def roll_back_deploy(conn, live: Path, previous: Path) -> float:
    def work():
        live.write_text("bad deploy\n")
        shutil.copy(previous, live)
    return _timed("deploy", conn, work)
