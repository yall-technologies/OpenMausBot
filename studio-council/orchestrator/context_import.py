"""Write an exported context folder back, one file at a time."""

from pathlib import Path


def import_bytes(dest: Path, blob: dict[str, bytes]) -> None:
    for relative, data in blob.items():
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
