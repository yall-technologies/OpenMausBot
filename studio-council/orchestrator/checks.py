"""Commands the standing loops run. Each one exits 0, 10, or another code."""

import hashlib
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

from orchestrator.db.loop_store import LoopStore
from orchestrator.db.unit import Unit, open_db
from orchestrator import stage_checks as later


def self_watch(db: Path, min_free: int) -> int:
    if not db.exists():
        print("db missing")
        return 10
    free = shutil.disk_usage(db).free
    print(f"free {free}")
    if free < min_free:
        return 10
    return 0


def heartbeat(db: Path) -> int:
    stamp = db.with_name("heartbeat.txt")
    stamp.write_text(datetime.now().isoformat(timespec="seconds"))
    print(f"heartbeat {stamp.stat().st_size}")
    return 0


def uptime(probe: Path | None) -> int:
    if probe is None or not probe.exists():
        print("probe clear")
        return 0
    text = probe.read_text()
    print(text.strip())
    if "down" in text.lower():
        return 10
    return 0


def key_calendar(db: Path, within_days: int, now: datetime) -> int:
    conn = open_db(db)
    try:
        keys = LoopStore(Unit(conn)).keys()
    finally:
        conn.close()
    limit = now + timedelta(days=within_days)
    soon = []
    for row in keys:
        if not row["expires_at"]:
            continue
        when = datetime.fromisoformat(row["expires_at"])
        if when <= limit:
            soon.append(row["expires_at"])
    if soon:
        print("expiring " + " ".join(soon))
        return 10
    print(f"keys {len(keys)}")
    return 0


def vendor_limits(path: Path, minimum: int) -> int:
    remaining = int(json.loads(path.read_text())["remaining"])
    print(f"remaining {remaining}")
    if remaining < minimum:
        return 10
    return 0


def backup(folder: Path) -> int:
    files = [path for path in folder.glob("*") if path.is_file()] if folder.exists() else []
    print(f"backups {len(files)}")
    if not files:
        return 10
    return 0


def dependency_scan(root: Path) -> int:
    modules = list(root.glob("*.py"))
    print(f"modules {len(modules)}")
    if not modules:
        return 10
    return 0


def capability(path: Path) -> int:
    if not path.exists():
        print("capabilities missing")
        return 10
    rows = json.loads(path.read_text())
    print(f"capabilities {len(rows)}")
    return 0 if rows else 10


def canary(left: Path | None, right: Path | None) -> int:
    if left is None or right is None or not left.exists() or not right.exists():
        print("canary idle")
        return 0
    same = hashlib.sha256(left.read_bytes()).hexdigest() == hashlib.sha256(right.read_bytes()).hexdigest()
    print("match" if same else "drift")
    return 0 if same else 10


def main(argv: list[str]) -> int:
    command = argv[1]
    args = argv[2:]

    def flag(name: str, default: str | None = None) -> str | None:
        if name not in args:
            return default
        return args[args.index(name) + 1]

    if command == "self-watch":
        return self_watch(Path(flag("--db")), int(flag("--min-free", "1")))
    if command == "heartbeat":
        return heartbeat(Path(flag("--db")))
    if command == "uptime":
        probe = flag("--probe")
        return uptime(Path(probe) if probe else None)
    if command == "key-calendar":
        now = datetime.fromisoformat(flag("--now")) if flag("--now") else datetime.now()
        return key_calendar(Path(flag("--db")), int(flag("--within", "10")), now)
    if command == "vendor-limits":
        return vendor_limits(Path(flag("--file")), int(flag("--min", "1")))
    if command == "backup":
        return backup(Path(flag("--dir")))
    if command == "deps":
        return dependency_scan(Path(flag("--root")))
    if command == "capability":
        return capability(Path(flag("--file")))
    if command == "canary":
        left, right = flag("--left"), flag("--right")
        return canary(Path(left) if left else None, Path(right) if right else None)
    if command == "mail-health":
        return later.mail_health(Path(flag("--file")))
    if command == "tracker-canary":
        return later.tracker_canary(Path(flag("--db")))
    if command == "failed-payment":
        return later.failed_payment(Path(flag("--file")))
    if command == "key-identity":
        return later.key_identity(Path(flag("--db")))
    if command == "inspector-sample":
        return later.inspector_sample(Path(flag("--db")))
    if command == "weekly-cost":
        return later.weekly_cost(Path(flag("--db")), int(flag("--max-tokens", "100000")))
    if command == "support-inbox":
        return later.support_inbox(Path(flag("--db")), int(flag("--max-open", "50")))
    if command == "error-tracker":
        return later.error_tracker(Path(flag("--db")), int(flag("--max-open", "0")))
    if command == "in-app-report":
        return later.in_app_report(Path(flag("--db")))
    if command == "cloud-uptime":
        return later.cloud_uptime(Path(flag("--probe")))
    if command == "heartbeat-stale":
        now = datetime.fromisoformat(flag("--now")) if flag("--now") else datetime.now()
        return later.heartbeat_stale(Path(flag("--db")), int(flag("--max-age", "600")), now)
    if command == "responder-grade":
        return later.responder_grade(Path(flag("--file")))
    if command == "preview-journey":
        return later.preview_journey(Path(flag("--file")))
    if command == "staged-release":
        return later.staged_release(Path(flag("--file")))
    if command == "honest-numbers":
        return later.honest_numbers(Path(flag("--file")))
    print(f"unknown check {command}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
