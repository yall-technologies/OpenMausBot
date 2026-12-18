"""Design checks on a fixture tree: catalog, theme, glossary, sizes, and probes."""

import json
import re
from pathlib import Path

SIZES = ((390, 844), (1440, 900))


def catalog_gaps(ui_dir: Path, listed: list[str]) -> list[str]:
    names = [path.name for path in sorted(ui_dir.glob("*")) if path.is_file()]
    return [name for name in names if name not in listed]


def catalog_status(host: str) -> int:
    production = host == "horsegpt.com" or (host.endswith(".horsegpt.com") and not host.startswith("dev."))
    return 404 if production else 200


def theme_problems(css: str, slug: str) -> list[str]:
    problems = []
    scoped = f'[data-app="{slug}"]'
    if "font-family" in css or re.search(r"(^|\n)\s*button\b", css):
        problems.append("theme adds a component or a type style")
    for block in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        selector, body = block[0], block[1]
        if "--" in body and scoped not in selector:
            problems.append("token changes outside [data-app]")
    return problems


def off_token(root: Path) -> list[str]:
    problems = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in {".css", ".tsx"}:
            continue
        if path.name == "globals.css":
            continue
        text = path.read_text()
        if re.search(r"#[0-9a-fA-F]{3,8}\b|font-family|border-radius", text):
            problems.append(path.name)
    return problems


def control_place(root: Path, name: str, listed: list[str]) -> list[str]:
    ui = root / "components" / "ui" / name
    elsewhere = [path for path in root.rglob(name) if path != ui]
    problems = []
    if not ui.is_file() or elsewhere:
        problems.append(f"{name} is not only in components/ui")
    if name not in listed:
        problems.append(f"{name} has no catalog entry")
    return problems


def brief_for(names: list[str]) -> str:
    return "Catalog: " + ", ".join(names)


def size_gaps(runs: list[tuple[int, int]]) -> list[str]:
    found = set(runs)
    return [f"{width}x{height}" for width, height in SIZES if (width, height) not in found]


def spelling(text: str, glossary: dict) -> list[str]:
    problems = []
    for token in re.findall(r"[A-Za-z]+", text):
        word = token.lower()
        if word in glossary:
            continue
        for term in glossary:
            if _close(word, term):
                problems.append(word)
                break
    return problems


def _close(word: str, term: str) -> bool:
    if abs(len(word) - len(term)) > 1 or word == term:
        return False
    if len(word) == len(term):
        return sum(left != right for left, right in zip(word, term)) == 1
    longer, shorter = (word, term) if len(word) > len(term) else (term, word)
    for index in range(len(longer)):
        if longer[:index] + longer[index + 1:] == shorter:
            return True
    return False


def design_problems(doc: dict) -> list[str]:
    problems = []
    if not doc.get("component_map"):
        problems.append("missing component map")
    body = doc.get("body") or ""
    if "export function" in body or "```" in body:
        problems.append("design output contains code")
    return problems


def tap_problems(targets: list[dict]) -> list[str]:
    return [row["name"] for row in targets if int(row["w"]) < 24 or int(row["h"]) < 24]


def focus_problems(rings: list[dict]) -> list[str]:
    return [row["name"] for row in rings if not row.get("visible") or row.get("covered")]


def keyboard_problems(controls: list[dict]) -> list[str]:
    return [row["name"] for row in controls if not row.get("tab")]


def motion_problems(reduced: bool, animations: int) -> list[str]:
    if reduced and animations:
        return ["animation under reduced motion"]
    return []


def record_screen(conn, screen: str, score: int, new: bool, at: str) -> bool:
    from orchestrator.db.wave7_store import save_score
    save_score(conn, screen, score, at)
    return not (new and score < 90)


def load_glossary(path: Path | None = None) -> dict:
    target = path or Path(__file__).resolve().parents[1] / "control" / "glossary.json"
    return json.loads(target.read_text())
