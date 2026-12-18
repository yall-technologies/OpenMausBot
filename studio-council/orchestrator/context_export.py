"""Copy every file under a context folder, bytes unchanged."""

from pathlib import Path


def export_bytes(root: Path) -> dict[str, bytes]:
    blob = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            blob[str(path.relative_to(root))] = path.read_bytes()
    return blob
