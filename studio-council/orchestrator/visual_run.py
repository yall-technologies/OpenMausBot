"""Hash fixture shots and name a screen whose pixels changed outside the item."""

import hashlib
from pathlib import Path


def hashes(folder: Path) -> dict[str, str]:
    found = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            found[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def expected_names(screens: list[str], states: list[str], sizes: list[str]) -> list[str]:
    return [f"{screen}/{state}/{size}.png" for screen in screens for state in states for size in sizes]


def missing_shots(folder: Path, screens: list[str], states: list[str], sizes: list[str]) -> list[str]:
    have = set(hashes(folder))
    return [name for name in expected_names(screens, states, sizes) if name not in have]


def untouched_changes(before: dict[str, str], after: dict[str, str], touched: set[str]) -> list[str]:
    changed = [name for name in set(before) | set(after) if before.get(name) != after.get(name)]
    return [name for name in changed if name.split("/")[0] not in touched]
