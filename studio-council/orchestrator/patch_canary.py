"""Check that studio_ui.patch still applies to a host tree."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "patches" / "studio_ui.patch"


def check_patch(tree: Path, patch: Path | None = None) -> dict:
    proc = subprocess.run(
        ["git", "apply", "--check", str(patch or PATCH)],
        cwd=tree, capture_output=True, text=True,
    )
    detail = (proc.stderr or proc.stdout).strip()
    return {"ok": proc.returncode == 0, "detail": detail}
