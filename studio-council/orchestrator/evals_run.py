"""One job: run the regression set and publish the score to Phoenix."""

import hashlib
import json
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

from orchestrator.db import improve_io as io

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("fast", "full", "held_out", "bakeoff")


class EvalRefused(Exception):
    pass


def held_out_bit(case_id: str) -> int:
    digest = hashlib.sha256(case_id.encode()).digest()
    return int(int.from_bytes(digest[:4], "big") % 5 == 0)


def parse_case(text: str) -> dict:
    case: dict = {"assertions": []}
    current = None
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#") or raw.strip() == "assertions:":
            continue
        if raw.startswith("  - "):
            current = {}
            case["assertions"].append(current)
            key, value = raw[4:].split(": ", 1)
            current[key] = _value(value)
            continue
        if raw.startswith("    ") and current is not None:
            key, value = raw.strip().split(": ", 1)
            current[key] = _value(value)
            continue
        key, value = raw.split(": ", 1)
        case[key] = _value(value)
    if "id" not in case or "role" not in case or not case["assertions"]:
        raise EvalRefused("a case needs an id, a role, and a code assertion")
    return case


def _value(value: str):
    if value.startswith("[") or value.startswith("{"):
        return json.loads(value)
    return value


def load_cases(root: Path) -> list[dict]:
    found = []
    for path in sorted((root / "evals" / "cases").rglob("*.yaml")):
        data = parse_case(path.read_text())
        data["file"] = str(path.relative_to(root))
        data["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        found.append(data)
    return found


def run_case(case: dict, root: Path) -> bool:
    payload = case.get("input") or ""
    if isinstance(payload, dict):
        parsed = payload
        payload = json.dumps(payload)
    elif isinstance(payload, str) and payload.startswith("{"):
        parsed = json.loads(payload)
    else:
        parsed = {}
    prompt = (root / case["prompt"]).read_text() if case.get("prompt") else ""
    for assertion in case["assertions"]:
        kind = assertion["kind"]
        if kind == "required" and assertion["field"] not in parsed:
            return False
        if kind == "banned" and assertion["phrase"] in payload + prompt:
            return False
        if kind == "command":
            completed = subprocess.run(
                assertion["argv"], cwd=root, capture_output=True, text=True, timeout=30, check=False,
            )
            if completed.returncode != 0:
                return False
        if kind not in ("required", "banned", "command"):
            raise EvalRefused(f"unknown assertion {kind}")
    return True


def sync(conn, root: Path, now: str) -> None:
    for case in load_cases(root):
        if io.case_by_id(conn, case["id"]):
            continue
        io.insert_case(
            conn, case_id=case["id"], born_from=case.get("born_from") or "catalog", role=case["role"],
            file=case["file"], sha256=case["sha256"], held_out=held_out_bit(case["id"]), now=now,
        )


def select_fast(rows: list) -> list:
    eligible = [row for row in rows if row["held_out"] == 0]
    eligible.sort(key=lambda row: (-row["failures"], -_stamp(row["created_at"])))
    return eligible[:40]


def _stamp(value: str) -> float:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").timestamp()


def schedule_due(root: Path, suite: str, now: str) -> bool:
    schedule = json.loads((root / "control" / "evals_schedule.json").read_text())
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    if suite == "full":
        rule = schedule["full"]
        return moment.strftime("%A") == rule["weekday"] and moment.hour >= rule["start_hour"]
    if suite == "bakeoff":
        return moment.day == schedule["bakeoff"]["day_of_month"]
    return True


def run_suite(conn, root: Path, suite: str, *, now: str, phoenix_url: str, force: bool = False) -> dict:
    if suite not in SUITES:
        raise EvalRefused(f"unknown suite {suite}")
    if not force and not schedule_due(root, suite, now):
        raise EvalRefused(f"{suite} is not due")
    sync(conn, root, now)
    rows = list(io.list_cases(conn))
    chosen = _choose(rows, suite)
    passed = 0
    details = []
    for row in chosen:
        case = parse_case((root / row["file"]).read_text())
        ok = run_case(case, root)
        passed += int(ok)
        if not ok:
            io.bump_failure(conn, row["id"])
        details.append(f"{row['id']} {'pass' if ok else 'fail'}")
    log_dir = root / "evals" / "runs"
    log_dir.mkdir(parents=True, exist_ok=True)
    experiment = _publish(phoenix_url, {"suite": suite, "passed": passed, "total": len(chosen), "git_sha": _git_sha(root)})
    output = log_dir / f"{suite}-{now.replace(' ', 'T').replace(':', '')}.txt"
    output.write_text("\n".join(details) + "\n")
    run_id = io.insert_run(
        conn, suite=suite, git_sha=_git_sha(root), passed=passed, total=len(chosen),
        output_path=str(output), now=now, experiment=experiment,
    )
    return {"id": run_id, "passed": passed, "total": len(chosen), "experiment": experiment, "exit": 0 if passed == len(chosen) else 1}


def _choose(rows: list, suite: str) -> list:
    if suite == "fast":
        return select_fast(rows)
    if suite == "held_out":
        return [row for row in rows if row["held_out"] == 1]
    return list(rows)


def _git_sha(root: Path) -> str:
    completed = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        return "uncommitted"
    return completed.stdout.strip()


def _publish(url: str, payload: dict) -> str:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        body = json.loads(response.read().decode())
    if not body.get("id"):
        raise EvalRefused("phoenix experiment has no id")
    return body["id"]


def phoenix_url(root: Path) -> str:
    return json.loads((root / "control" / "phoenix.json").read_text())["experiments_url"]
