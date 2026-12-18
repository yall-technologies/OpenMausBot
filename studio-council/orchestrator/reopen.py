"""Reuse one workspace row and keep the finished tip on a tag."""

import subprocess
from pathlib import Path


def reopen(repo: Path, slug: str, item_id: str, rows: int) -> dict:
    if rows != 1:
        raise ValueError("a second workspace row is not allowed")
    tag = f"done/{slug}/{item_id}"
    subprocess.run(["git", "-C", str(repo), "tag", tag], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-B", f"app/{slug}", "main"], check=True)
    return {"tag": tag, "rows": 1, "path": str(repo)}
