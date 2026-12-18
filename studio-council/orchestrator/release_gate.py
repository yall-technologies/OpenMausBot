"""Release and visual gate for production UI. Demo copy and stub checks are refused."""

import re
from pathlib import Path

DEMO = re.compile(
    r"lorem ipsum|demo data|sample user|john doe|foo@example\.com|coming soon|not implemented|\bfixme\b|\btodo\b|placeholder copy|fixture data",
    re.IGNORECASE,
)
STUB = re.compile(
    r"orchestrator\.checks\s+ok|\becho\s+ok\b|\bchecks\s+ok\b|unverified check",
    re.IGNORECASE,
)


def release_ui(folder: Path) -> list[str]:
    problems = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix not in {".html", ".css", ".js"}:
            continue
        text = path.read_text(errors="ignore")
        if DEMO.search(text):
            problems.append(f"{path.name}: hardcoded demo placeholder")
        if STUB.search(text):
            problems.append(f"{path.name}: unverified check stub")
    return problems


def visual_gate(folder: Path) -> list[str]:
    return release_ui(folder)
