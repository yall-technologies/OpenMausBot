"""One token file drives the inbox and Mission Control."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "control" / "tokens.json"
CSS = ROOT / "ui" / "tokens.css"


def digest(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def render(data: dict) -> str:
    lines = "\n".join(f"  --{key}: {value};" for key, value in data.items())
    return f"/* tokens {digest(data)} */\n:root {{\n{lines}\n}}\n"


def load(path: Path | None = None) -> dict:
    return json.loads((path or SOURCE).read_text())


def write(path: Path | None = None) -> str:
    data = load()
    text = render(data)
    (path or CSS).write_text(text)
    return text


def matches(css_text: str, data: dict | None = None) -> bool:
    return f"/* tokens {digest(data or load())} */" in css_text
