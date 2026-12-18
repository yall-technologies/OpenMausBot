"""Heal 3 throws away the failed diff and starts from the last accepted commit."""

from pathlib import Path


def fresh_start(worktree: Path, accepted: Path, work_order: str, failures: list[str]) -> dict:
    if len(failures) < 3:
        raise ValueError("three failure lines")
    worktree.mkdir(parents=True, exist_ok=True)
    for path in worktree.rglob("*"):
        if path.is_file():
            path.unlink()
    target = worktree / "tree.txt"
    target.write_text(accepted.read_text())
    brief = work_order + "\n" + "\n".join(failures[:3])
    (worktree / "brief.md").write_text(brief)
    return {"tree": target.read_text(), "brief": brief, "failed_diff": ""}
