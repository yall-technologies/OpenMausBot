"""Drop scratch files older than seven days and leave the newer ones."""

from datetime import datetime
from pathlib import Path


def sweep(folder: Path, now: str) -> list[str]:
    if not folder.is_dir():
        return []
    moment = datetime.strptime(now[:19], "%Y-%m-%d %H:%M:%S").timestamp()
    removed = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        if moment - path.stat().st_mtime > 7 * 24 * 3600:
            path.unlink()
            removed.append(path.name)
    return removed
