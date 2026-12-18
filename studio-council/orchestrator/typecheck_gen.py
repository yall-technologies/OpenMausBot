"""Check a generated type file names every column from the spec."""

from pathlib import Path


def check(path: Path, columns: list[str]) -> list[str]:
    text = path.read_text()
    if not text.startswith("export type "):
        return ["missing export type"]
    missing = [name for name in columns if f"{name}:" not in text]
    return [f"missing {name}" for name in missing]
