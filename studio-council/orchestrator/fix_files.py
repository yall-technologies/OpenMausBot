"""One job: write one unified diff, apply it with patch, and commit or revert it."""

import difflib
import subprocess
from pathlib import Path


class DiffError(Exception):
    pass


def unified_diff(path: str, old: str, new: str) -> str:
    old_lines = old.splitlines(keepends=True)
    new_lines = new.splitlines(keepends=True)
    if old_lines and not old_lines[-1].endswith("\n"):
        old_lines[-1] += "\n"
    if new_lines and not new_lines[-1].endswith("\n"):
        new_lines[-1] += "\n"
    text = "".join(difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{path}", tofile=f"b/{path}"))
    if not text.endswith("\n"):
        text += "\n"
    return text


def apply_patch(root: Path, diff_text: str, *, reverse: bool = False) -> None:
    command = ["patch", "-p1", "--forward", "--batch", "--silent"]
    if reverse:
        command.append("-R")
    completed = subprocess.run(command, cwd=root, input=diff_text, text=True, capture_output=True, check=False)
    if completed.returncode != 0:
        raise DiffError(completed.stderr.strip() or completed.stdout.strip() or "patch failed")


def commit_paths(repo: Path, paths: list[str], message: str) -> str:
    subprocess.run(["git", "add", "--", *paths], cwd=repo, check=True, capture_output=True)
    completed = subprocess.run(
        ["git", "commit", "-m", message], cwd=repo, capture_output=True, text=True, check=False,
    )
    if completed.returncode != 0:
        raise DiffError(completed.stderr.strip() or completed.stdout.strip() or "git commit failed")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True)
    return sha.stdout.strip()


def revert_commit(repo: Path, sha: str) -> str:
    completed = subprocess.run(
        ["git", "revert", "--no-edit", sha], cwd=repo, capture_output=True, text=True, check=False,
    )
    if completed.returncode != 0:
        raise DiffError(completed.stderr.strip() or completed.stdout.strip() or "git revert failed")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True)
    return head.stdout.strip()
