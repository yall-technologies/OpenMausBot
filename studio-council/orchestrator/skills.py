"""Team-file skills stay enabled, and a changed playbook must be applied again."""

import hashlib
from pathlib import Path


def skill_entries(text: str) -> list[dict]:
    entries = []
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("- file:"):
            if current:
                entries.append(current)
            current = {"file": line.split(":", 1)[1].strip()}
        elif current is not None and "enabled" not in current and line.startswith("enabled:"):
            current["enabled"] = line.split(":", 1)[1].strip() == "true"
    if current:
        entries.append(current)
    return entries


def all_enabled(entries: list[dict]) -> bool:
    return bool(entries) and all(entry.get("enabled") is True for entry in entries)


def stamp(entries: list[dict], root: Path) -> str:
    digest = hashlib.sha256()
    for entry in entries:
        digest.update(entry["file"].encode())
        digest.update((root / entry["file"]).read_bytes())
    return digest.hexdigest()


def needs_reapply(previous: str, current: str) -> bool:
    return previous != current
