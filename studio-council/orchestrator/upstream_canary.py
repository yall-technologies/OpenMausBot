"""Upgrade MausBot only after the contract passes on a spare copy."""

import shutil
import subprocess
from pathlib import Path


def _run(args: list[str], cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)


def _install(cwd: Path) -> None:
    if (cwd / "package.json").is_file() and shutil.which("pnpm"):
        _run(["pnpm", "install"], cwd)


def _rev(cwd: Path) -> str:
    completed = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, check=True, capture_output=True, text=True)
    return completed.stdout.strip()


def upgrade(live: Path, upstream: str, date: str, contract) -> dict:
    tag = f"studio/live-{date}"
    remotes = subprocess.run(["git", "remote"], cwd=live, check=True, capture_output=True, text=True)
    if "upstream" in remotes.stdout.split():
        _run(["git", "fetch", "upstream"], live)
    _run(["git", "tag", tag], live)
    canary = live.parent / "_omb_canary"
    _run(["git", "worktree", "add", str(canary), upstream], live)
    _install(canary)
    green = bool(contract(canary))
    before = _rev(live)
    if not green:
        _run(["git", "worktree", "remove", "--force", str(canary)], live)
        return {"merged": False, "live": before, "tag": tag}
    _run(["git", "merge", "--ff-only", upstream], live)
    _install(live)
    return {"merged": True, "live": _rev(live), "tag": tag, "canary": str(canary)}


def way_back(live: Path, tag: str) -> str:
    _run(["git", "checkout", tag], live)
    return _rev(live)
