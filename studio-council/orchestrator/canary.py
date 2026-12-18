"""One job: plant one known failure and record the tag root_cause names."""

import json
import shutil
from datetime import datetime
from pathlib import Path

from orchestrator.db import night_io
from orchestrator.root_cause import classify

ROOT = Path(__file__).resolve().parents[1]
CANARY = ROOT / "evals" / "canary"
CASES = ("broken-tool", "skipped-step", "hidden-memory", "vague-brief")
HELD_BACK = CANARY / "held_back.py"


def case_for(now: str) -> str:
    day = datetime.strptime(now, "%Y-%m-%d %H:%M:%S").timetuple().tm_yday
    return CASES[day % len(CASES)]


def load_case(name: str, studio: Path | None = None) -> dict:
    if studio is not None:
        local = studio / "evals" / "canary" / name / "case.json"
        if local.is_file():
            return json.loads(local.read_text())
    return json.loads((CANARY / name / "case.json").read_text())


def prepare_worktree(path: Path, rule: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "task.txt").write_text("same task\n")
    (path / "rule.txt").write_text(rule + "\n")
    shutil.copyfile(HELD_BACK, path / "held_back.py")
    (path / "check.json").write_text(json.dumps({"argv": ["python3", "held_back.py"]}))
    (path / "brief.json").write_text(json.dumps({
        "added_memory": "", "compiled_from": "", "hands_model": "hands-a",
        "original_model": "hands-a", "returned_ids": [],
    }, sort_keys=True))


def run_case(conn, studio: Path, now: str, name: str | None = None) -> dict:
    chosen = name or case_for(now)
    spec = load_case(chosen, studio)
    worktree = studio / "reports" / "night" / now[:10] / "canary" / spec["ref"]
    prepare_worktree(worktree, spec["rule"])
    night_io.plant_failure(conn, spec, str(worktree), now)
    conn.commit()
    classified = classify(conn, spec["ref"], night=True, now=now)
    tag = classified.get("tag")
    caught = tag == spec["expect"]
    return {"case": chosen, "expect": spec["expect"], "tag": tag, "caught": caught, "ref": spec["ref"]}
