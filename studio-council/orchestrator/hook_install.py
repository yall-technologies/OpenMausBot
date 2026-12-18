"""Install the file gate as a pre-commit hook and run it after a hands pass."""

import os
import stat
from pathlib import Path

from orchestrator.file_gate import decide

HOOK = """#!/bin/sh
export PYTHONPATH="{code}"
files=$(git diff --cached --name-only --diff-filter=ACM)
for path in $files; do
  python3 -c 'import sys; from orchestrator.file_gate import decide; reason = decide(sys.argv[1]); raise SystemExit(0 if reason is None else 1)' "$path" || exit 1
done
"""


def install(repo: Path, code: Path) -> Path:
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK.format(code=code))
    hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
    return hook


def after_hands(paths: list[str]) -> None:
    for path in paths:
        reason = decide(path)
        if reason:
            raise ValueError(reason)


def hold_refused(root: Path, path: str, content: str) -> dict:
    reason = decide(path)
    if reason is None:
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content)
        return {"continued": True, "path": str(dest), "held": False}
    dest = root / "scratch" / "held" / Path(path).name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content)
    return {"continued": True, "path": str(dest), "held": True, "reason": reason}


def code_root() -> Path:
    return Path(os.environ.get("STUDIO_CODE", Path(__file__).resolve().parents[1]))
