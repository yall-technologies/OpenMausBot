"""One function: save big output by its hash."""

import hashlib
from pathlib import Path


def save_output(directory: Path, content: bytes) -> str:
    digest = hashlib.sha256(content).hexdigest()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / digest).write_bytes(content)
    return digest
