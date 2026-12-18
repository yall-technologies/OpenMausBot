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
    case: dict = {"assert": [], "role": "engineering"}
    current = None
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#") or raw.strip() in {"vars:", "assert:"}:
            continue
        if raw.startswith("  - type:"):
            current = {"type": raw.split(": ", 1)[1].strip()}
            case["assert"].append(current)
            continue
        if raw.startswith("    value:") and current is not None:
            current["value"] = raw.split(": ", 1)[1].strip().strip("'\"")
            continue
        if raw.startswith("  input:"):
            case["input"] = _value(raw.split(": ", 1)[1].strip())
            continue
        if ": " not in raw:
            continue
        key, value = raw.split(": ", 1)
        case[key.strip()] = _value(value.strip())
    if "description" in case and "id" not in case:
        case["id"] = case["description"]
    if "id" not in case or not case["assert"]:
        raise EvalRefused("a case needs an id and a code assertion")
    return case


def _value(value: str):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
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
    prompt = ""
    if case.get("prompt"):
        prompt = (root / case["prompt"]).read_text()
    for assertion in case["assert"]:
        kind = assertion["type"]
        if kind == "is-json":
            json.loads(payload if isinstance(payload, str) else json.dumps(payload))
        elif kind == "contains-json":
            if assertion["value"] not in parsed:
                return False
        elif kind == "not-contains":
            if assertion["value"] in str(payload) + prompt:
                return False
        elif kind == "python":
            script = assertion["value"]
            if script.startswith("file://"):
                script = str(root / script.removeprefix("file://"))
            completed = subprocess.run(
                ["python3", script], cwd=root, capture_output=True, text=True, timeout=30, check=False,
            )
            if completed.returncode != 0:
                return False
        else:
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


def _with_failures(conn, rows: list) -> list:
    counts: dict[str, int] = {}
    for record in io.output_paths(conn):
        path = Path(record["output_path"])
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            if line.endswith(" fail"):
                case_id = line[: -len(" fail")]
                counts[case_id] = counts.get(case_id, 0) + 1
    found = []
    for row in rows:
        item = dict(row)
        item["failures"] = counts.get(row["id"], 0)
        found.append(item)
    return found


def select_fast(rows: list) -> list:
    eligible = [row for row in rows if row["held_out"] == 0]
    eligible.sort(key=lambda row: (-row["failures"], -_stamp(row["created_at"])))
    return eligible[:40]


def _stamp(value: str) -> float:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").timestamp()


def schedule_due(suite: str, now: str) -> bool:
    moment = datetime.strptime(now, "%Y-%m-%d %H:%M:%S")
    if suite == "full":
        return moment.strftime("%A") == "Sunday" and moment.hour >= 18
    if suite == "bakeoff":
        return moment.day == 1
    return True


def run_suite(conn, root: Path, suite: str, *, now: str, phoenix_url: str, force: bool = False) -> dict:
    if suite not in SUITES:
        raise EvalRefused(f"unknown suite {suite}")
    if not force and not schedule_due(suite, now):
        raise EvalRefused(f"{suite} is not due")
    sync(conn, root, now)
    rows = _with_failures(conn, list(io.list_cases(conn)))
    chosen = _choose(rows, suite)
    passed = 0
    details = []
    for row in chosen:
        case = parse_case((root / row["file"]).read_text())
        ok = run_case(case, root)
        passed += int(ok)
        details.append(f"{row['id']} {'pass' if ok else 'fail'}")
    log_dir = root / "evals" / "runs"
    log_dir.mkdir(parents=True, exist_ok=True)
    experiment = _publish(phoenix_url, {"suite": suite, "passed": passed, "total": len(chosen), "git_sha": _git_sha(root)})
    output = log_dir / f"{suite}-{now.replace(' ', 'T').replace(':', '')}.txt"
    output.write_text(f"phoenix {experiment}\n" + "\n".join(details) + "\n")
    run_id = io.insert_run(
        conn, suite=suite, git_sha=_git_sha(root), passed=passed, total=len(chosen),
        output_path=str(output), now=now,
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


def phoenix_url() -> str:
    import os
    return os.environ.get("PHOENIX_COLLECTOR_URL", "http://127.0.0.1:6006/v1/experiments")
