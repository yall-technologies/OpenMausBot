"""Two ideas reach Shown working only when each diff stays inside its own slug."""

import subprocess
from pathlib import Path


def changed_files(worktree: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(worktree), "diff", "--name-only", "origin/main"],
        check=True, capture_output=True, text=True,
    )
    return [line for line in proc.stdout.splitlines() if line.strip()]


def mark_shown(control, worktree: Path, slug: str) -> list[str]:
    names = changed_files(worktree)
    foreign = [name for name in names if not name.startswith(f"{slug}/")]
    if foreign:
        raise ValueError(f"{slug} touches {foreign[0]}")
    control.set_state(slug, "Shown working")
    return names
