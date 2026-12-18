"""Design checks over a fixture tree: hex outside tokens, raw controls, eight states, catalog."""

import re
from pathlib import Path

from orchestrator.db.release_store import write_finding

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
EIGHT = (
    "loading", "empty", "error", "no permission", "offline",
    "success", "first use", "too much content",
)


def problems(root: Path) -> list[str]:
    catalog = set()
    catalog_file = root / "catalog.txt"
    if catalog_file.exists():
        catalog = {line.strip() for line in catalog_file.read_text().splitlines() if line.strip()}
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".css", ".html", ".tsx"}:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text()
        if path.suffix == ".css" and "tokens" not in rel and HEX.search(text):
            found.append(f"{rel}: hex outside tokens")
        if "<button" in text and "/ui/" not in f"/{rel}":
            found.append(f"{rel}: raw button")
        if rel.startswith("screens/"):
            missing = [state for state in EIGHT if state not in text]
            if missing:
                found.append(f"{rel}: missing {missing[0]}")
        if rel.startswith("components/") and "/ui/" not in f"/{rel}" and path.stem not in catalog:
            found.append(f"{rel}: no catalog entry")
    return found


def record(conn, root: Path, at: str) -> list[str]:
    found = problems(root)
    for item in found:
        path, _, problem = item.partition(": ")
        write_finding(conn, path, problem or item, at)
    return found
