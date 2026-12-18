"""Compare worktrees with the registry, and refuse a surprise HorseGPT copy."""

import subprocess
from pathlib import Path

from orchestrator.db.ids import new_id

IGNORED = {"node_modules", ".next", "_studio"}
QUIET = {"node_modules", ".next"}


class Escalation(Exception):
    def __init__(self, folder: str):
        self.folder = folder
        super().__init__(folder)


def inspect(folder_name: str, exists: bool) -> Escalation | None:
    if not exists or folder_name in QUIET:
        return None
    if folder_name == "horsegpt-copy":
        raise Escalation(folder_name)
    return None


def worktree_paths(horse: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(horse), "worktree", "list", "--porcelain"],
        check=True, capture_output=True, text=True,
    )
    return [line.split(" ", 1)[1] for line in proc.stdout.splitlines() if line.startswith("worktree ")]


def known_names(path: Path) -> set[str]:
    return {line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")}


def guard(studio, projects: Path, known_file: Path, now: str) -> dict:
    horse = Path(studio.horse)
    registered = {row["path"] for row in studio.control.workspaces()}
    listed = [path for path in worktree_paths(horse) if path != str(horse)]
    unknown_trees = [path for path in listed if path not in registered]
    unknown_dirs = []
    allowed = known_names(known_file)
    if projects.exists():
        for child in projects.iterdir():
            if child.name in IGNORED or not child.is_dir():
                continue
            if child.name not in allowed:
                unknown_dirs.append(child.name)
    paused = []
    for path in unknown_trees:
        slug = Path(path).name
        if studio.control.workspace(slug):
            studio.control.pause_workspace(slug)
            paused.append(slug)
        studio.control.escalate(new_id(), slug if studio.control.workspace(slug) else None, f"unregistered worktree {path}", now)
    for name in unknown_dirs:
        studio.control.escalate(new_id(), None, f"unknown folder {name}", now)
    return {"unknown_trees": unknown_trees, "unknown_dirs": unknown_dirs, "paused": paused, "deleted": []}
