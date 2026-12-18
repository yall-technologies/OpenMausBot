"""Baseline check and the three largest files handed to @ops-support."""

import json
from pathlib import Path

from orchestrator.db.ids import new_id
from orchestrator.quality_gate import run_quality

NAME = ".studio-quality-baseline.json"


def _key(row: dict) -> str:
    return f"{row['file']}|{row['rule']}"


def _read(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {}
    rows = json.loads(path.read_text())["violations"]
    return {_key(row): int(row["count"]) for row in rows}


def _write(path: Path, measured: dict[str, int]) -> None:
    rows = [{"file": key.split("|", 1)[0], "rule": key.split("|", 1)[1], "count": count} for key, count in sorted(measured.items())]
    path.write_text(json.dumps({"violations": rows}, indent=2) + "\n")


def measured(root: Path) -> dict[str, int]:
    result = run_quality(root, changed=None)
    return {_key(row): int(row["count"]) for row in result["violations"] if row["rule"] != "max-lines-warn"}


def write_baseline(root: Path) -> Path:
    path = root / NAME
    _write(path, measured(root))
    return path


def check_baseline(root: Path, accepted: dict[str, int] | None, rewrite: bool) -> dict:
    path = root / NAME
    recorded = _read(path)
    current = measured(root)
    problems = []
    if accepted is not None and set(recorded) - set(accepted):
        problems.append("baseline grew")
    for key, count in current.items():
        if key not in recorded:
            problems.append(f"{key}: not in baseline")
        elif count > recorded[key]:
            problems.append(f"{key}: worse")
    shrunk = not problems and any(current.get(key, 0) < count for key, count in recorded.items())
    if shrunk and rewrite and not problems:
        _write(path, current)
    return {"ok": not problems, "problems": problems, "rewritten": bool(shrunk and rewrite and not problems)}


def largest_files(root: Path, limit: int = 3) -> list[str]:
    ranked = [row for row in json.loads((root / NAME).read_text())["violations"] if row["rule"] == "max-lines"]
    ranked.sort(key=lambda row: (-int(row["count"]), row["file"]))
    return [row["file"] for row in ranked[:limit]]


def file_splits(studio, root: Path, at: str) -> list[str]:
    names = largest_files(root, 3)
    with studio.unit.transaction():
        for name in names:
            studio.inbox.file_item(new_id(), "plan", f"split {name}", None, [f"baseline:{at}"])
    return names
