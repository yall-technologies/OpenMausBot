"""Run the standing loops from loops.json. Checks are commands, not model calls."""

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

from orchestrator.db.ids import new_id

EXEMPT = frozenset({
    "studio-self-watch", "mac-heartbeat", "uptime-journey",
    "key-calendar", "vendor-limits", "backup-check",
})
FIELDS = ("id", "owner", "stage", "every", "check", "threshold", "opens", "max_seconds")
INCIDENT_LOOPS = frozenset({"uptime-journey", "error-tracker"})
_DUMMY = re.compile(
    r"(?:^|[\s;&|]+)(?:true|:|echo\s+ok)(?:$|[\s;&|]+)|orchestrator\.checks\s+ok\b",
    re.IGNORECASE,
)


def dummy_check(command: str) -> bool:
    text = command.strip()
    if text in {":", "true", "echo ok", "echo OK"}:
        return True
    return _DUMMY.search(text) is not None


def load_loops(path: Path) -> list[dict]:
    rows = json.loads(path.read_text())
    if len(rows) != 24:
        raise ValueError(f"loops.json has {len(rows)} rows, need 24")
    for row in rows:
        missing = [field for field in FIELDS if field not in row]
        if missing:
            raise ValueError(f"{row.get('id')} missing {missing}")
        if dummy_check(row["check"]):
            raise ValueError(f"{row['id']} check is a dummy: {row['check']}")
    return rows


def parse_every(text: str) -> int:
    if not text.endswith("s") or not text[:-1].isdigit():
        raise ValueError(f"every must be seconds, got {text}")
    return int(text[:-1])


def order_loops(loops: list[dict], usage_short: bool) -> list[dict]:
    if not usage_short:
        return list(loops)
    return sorted(loops, key=lambda row: (0 if row.get("has_deadline") else 1, row["id"]))


def _result(exit_code: int) -> str:
    if exit_code == 0:
        return "fine"
    if exit_code == 10:
        return "tripped"
    return "broken"


def word_item(template: str, output: str) -> str:
    numbers = [token for token in output.split() if token.isdigit()]
    text = f"{template}: {output.strip()}"
    for number in numbers:
        if number not in text:
            text = f"{text} {number}"
    return text


def _last_run(runs: list[dict], loop_id: str) -> dict | None:
    mine = [row for row in runs if row["loop_id"] == loop_id and not row["by_hand"]]
    if not mine:
        return None
    return max(mine, key=lambda row: row["started_at"])


def due(loop: dict, runs: list[dict], now: datetime) -> bool:
    last = _last_run(runs, loop["id"])
    if last is None:
        return True
    elapsed = (now - datetime.fromisoformat(last["started_at"])).total_seconds()
    return elapsed >= parse_every(loop["every"])


def run_check(command: str, max_seconds: int, db_path: Path) -> tuple[int, str]:
    if dummy_check(command):
        raise ValueError(f"refusing dummy check: {command}")
    root = Path(__file__).resolve().parents[1]
    rendered = command.replace("{db}", str(db_path))
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root) + os.pathsep + env.get("PYTHONPATH", "")
    try:
        proc = subprocess.run(
            rendered, shell=True, capture_output=True, text=True, timeout=max_seconds,
            cwd=str(root), env=env,
        )
    except subprocess.TimeoutExpired as exc:
        return 1, (exc.stdout or "") if isinstance(exc.stdout, str) else "timeout"
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def run_one(studio, loop: dict, now: datetime, by_hand: int = 0, proxy_log: Path | None = None) -> dict:
    started = datetime.now()
    code, output = run_check(loop["check"], int(loop["max_seconds"]), studio.db_path)
    result = _result(code)
    stamp = now.isoformat(timespec="seconds")
    item_id = None
    if result == "tripped":
        signature = hashlib.sha256(output.encode()).hexdigest()[:16]
        existing = studio.inbox.loop_item(loop["id"], signature)
        if existing:
            studio.inbox.bump_trip(existing["id"])
            item_id = existing["id"]
        else:
            item_id = new_id()
            studio.inbox.file_item(item_id, "bug", word_item(loop["opens"], output), None, [f"loop:{loop['id']}"], signature, loop["id"])
        if loop["id"] in INCIDENT_LOOPS:
            studio.loops.add_incident(new_id(), loop["id"], stamp, loop["id"])
    seconds = (datetime.now() - started).total_seconds()
    studio.loops.add_run(new_id(), loop["id"], stamp, seconds, result, code, output[-500:], item_id, 0, by_hand)
    return {"id": loop["id"], "result": result, "exit_code": code, "item_id": item_id}


def run_due(studio, now: datetime, usage_short: bool = False, proxy_log: Path | None = None) -> list[dict]:
    stage = int(studio.control.control("stage") or "1")
    selected = [row for row in studio.loop_rows if int(row["stage"]) <= stage]
    ran = []
    for loop in order_loops(selected, usage_short):
        if due(loop, studio.loops.runs(), now):
            ran.append(run_one(studio, loop, now, 0, proxy_log))
    return ran


def propose(studio, loop_id: str) -> str:
    known = {row["id"]: row for row in studio.loop_rows}
    if loop_id not in known:
        return "rejected"
    if int(known[loop_id]["stage"]) > int(studio.control.control("stage") or "1"):
        return "rejected"
    if loop_id in EXEMPT:
        return "accepted"
    if len(studio.loops.hand_runs(loop_id)) < 3:
        return "rejected"
    return "accepted"


def watch(studio, loop_id: str, items: list[dict], now: str) -> list[str]:
    cursor = studio.loops.cursor(loop_id)
    last = cursor["last_item_id"] if cursor else ""
    taken = []
    for item in sorted(items, key=lambda row: row["id"]):
        if item["id"] <= last:
            continue
        taken.append(item["id"])
        studio.loops.move_cursor(loop_id, item["id"], now)
        last = item["id"]
    return taken


def report(studio, now: datetime) -> str:
    stage = int(studio.control.control("stage") or "1")
    runs = studio.loops.runs()
    for loop in studio.loop_rows:
        if int(loop["stage"]) > stage:
            continue
        last = _last_run(runs, loop["id"])
        if last is None:
            continue
        elapsed = (now - datetime.fromisoformat(last["started_at"])).total_seconds()
        if elapsed > 2 * parse_every(loop["every"]):
            return "RED"
    return "OK"
