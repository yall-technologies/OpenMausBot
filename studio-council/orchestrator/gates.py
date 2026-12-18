"""Run a worktree gate and keep a stable signature of a type error."""

import hashlib
import re
from pathlib import Path

TYPE_ERROR = re.compile(r":\s*number\s*=\s*([\"']).*?\1")


def typecheck(root: Path) -> dict:
    errors = []
    for path in sorted(root.rglob("*.ts")):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if TYPE_ERROR.search(line):
                errors.append(f"{path.name}:{number}: type error: number assigned a string")
    body = "\n".join(errors)
    return {
        "exit": 1 if errors else 0,
        "signature": hashlib.sha256(body.encode()).hexdigest() if errors else "",
        "errors": errors,
    }
