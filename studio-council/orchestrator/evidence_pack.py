"""Build an inspector pack from proof files on disk."""

import hashlib
from pathlib import Path


def build(root: Path, items: list[dict]) -> dict:
    packed = []
    for item in items:
        path = root / item["proof"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() and path.stat().st_size else ""
        packed.append({"name": item["name"], "proof": item["proof"], "passed": item["passed"], "sha256": digest})
    return {"items": packed}
