"""Stage 2 and 3 loop checks. Each one reads a file or the tracker and exits 0 or 10."""

import json
from datetime import datetime
from pathlib import Path

from orchestrator.db.check_reads import (
    integrity,
    loop_tokens,
    open_incidents,
    pending_complaints,
    unhandled_reports,
    unproven_keys,
)
from orchestrator.db.unit import open_db


def _db(path: Path):
    conn = open_db(path)
    return conn


def mail_health(path: Path) -> int:
    report = json.loads(path.read_text())
    bounces = int(report["bounces"])
    limit = int(report.get("max_bounces", 5))
    print(f"bounces {bounces}")
    if not report.get("inbox_ok", False) or bounces > limit:
        return 10
    return 0


def tracker_canary(db: Path) -> int:
    if not db.exists():
        print("db missing")
        return 10
    conn = _db(db)
    try:
        state = integrity(conn)
    finally:
        conn.close()
    print(state)
    return 0 if state == "ok" else 10


def failed_payment(path: Path) -> int:
    failed = int(json.loads(path.read_text())["failed"])
    print(f"failed {failed}")
    return 10 if failed else 0


def key_identity(db: Path) -> int:
    conn = _db(db)
    try:
        count = unproven_keys(conn)
    finally:
        conn.close()
    print(f"unproven {count}")
    return 10 if count else 0


def inspector_sample(db: Path) -> int:
    from orchestrator.db.sample_store import file_wrong, recent_runs, wrong_judgement
    conn = _db(db)
    try:
        sample = recent_runs(conn, 10)
        wrong = [row for row in sample if wrong_judgement(row)]
        stamp = datetime.now().isoformat(timespec="seconds")
        for row in wrong:
            file_wrong(conn, row, stamp)
        conn.commit()
    finally:
        conn.close()
    print(f"sampled {len(sample)} wrong {len(wrong)}")
    return 10 if wrong else 0


def weekly_cost(db: Path, max_tokens: int) -> int:
    conn = _db(db)
    try:
        tokens = loop_tokens(conn)
    finally:
        conn.close()
    print(f"tokens {tokens}")
    return 10 if tokens > max_tokens else 0


def support_inbox(db: Path, max_open: int) -> int:
    conn = _db(db)
    try:
        count = pending_complaints(conn)
    finally:
        conn.close()
    print(f"complaints {count}")
    return 10 if count > max_open else 0


def error_tracker(db: Path, max_open: int) -> int:
    conn = _db(db)
    try:
        count = open_incidents(conn)
    finally:
        conn.close()
    print(f"open {count}")
    return 10 if count > max_open else 0


def in_app_report(db: Path) -> int:
    conn = _db(db)
    try:
        count = unhandled_reports(conn)
    finally:
        conn.close()
    print(f"reports {count}")
    return 10 if count else 0


def cloud_uptime(probe: Path) -> int:
    text = probe.read_text().strip().lower() if probe.exists() else "missing"
    print(text)
    return 10 if text != "up" else 0


def heartbeat_stale(db: Path, max_age: int, now: datetime) -> int:
    stamp = db.with_name("heartbeat.txt")
    if not stamp.exists():
        print("no stamp yet")
        return 0
    seen = datetime.fromisoformat(stamp.read_text().strip())
    age = (now - seen).total_seconds()
    print(f"age {int(age)}")
    return 10 if age > max_age else 0


def responder_grade(path: Path) -> int:
    wrong = int(json.loads(path.read_text())["wrong"])
    print(f"wrong {wrong}")
    return 10 if wrong else 0


def preview_journey(path: Path) -> int:
    journeys = json.loads(path.read_text())
    failed = [row["name"] for row in journeys if not row["passed"]]
    print(f"failed {len(failed)}")
    return 10 if failed else 0


def staged_release(path: Path) -> int:
    state = json.loads(path.read_text())
    print(f"stage {state['stage']}")
    return 10 if state.get("bad") else 0


def honest_numbers(path: Path) -> int:
    state = json.loads(path.read_text())
    print(f"result {state['result']}")
    if state["result"] != state["previous"]:
        return 10
    return 0
