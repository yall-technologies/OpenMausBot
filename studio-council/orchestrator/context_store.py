"""One decision in the user's folder, and a brief that cannot see another user's folder."""

import json
from pathlib import Path


def store_decision(root: Path, user: str, decision: dict) -> Path:
    path = root / user / "decisions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(decision, sort_keys=True) + "\n")
    return path


def next_brief(root: Path, user: str, project: str) -> str:
    parts = []
    decisions = root / user / "decisions.jsonl"
    if decisions.exists():
        parts.append(decisions.read_text(encoding="utf-8"))
    project_dir = root / user / "projects" / project
    if project_dir.exists():
        for path in sorted(project_dir.rglob("*")):
            if path.is_file():
                parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)

