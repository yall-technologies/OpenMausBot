"""The catalog of shelves. A plan with no hit on an applicable shelf fails."""

import json
from pathlib import Path

SHELVES = (
    {"id": "code", "title": "Code and shared pieces", "source": "orchestrator"},
    {"id": "screens", "title": "Screens, components, UI and UX patterns", "source": "components/ui"},
    {"id": "words", "title": "Words and definitions", "source": "glossary.json"},
    {"id": "miniapps", "title": "Mini apps and their tables", "source": "registry.json"},
    {"id": "tables", "title": "Tables of the Studio itself", "source": "db/migrations"},
    {"id": "tools", "title": "Tools and abilities", "source": "control"},
    {"id": "features", "title": "MausBot features", "source": "control/loops.json"},
    {"id": "procedures", "title": "Procedures and lessons", "source": "control/routines"},
    {"id": "ideas", "title": "Ideas: parked, planned, built", "source": "ideas"},
    {"id": "owner", "title": "What the Owner said", "source": "memory/owner"},
)


def rebuild(path: Path) -> dict:
    catalog = {"shelves": list(SHELVES), "terms": {}, "components": {}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog, indent=2) + "\n")
    return catalog


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def hits(catalog: dict, goal: str) -> list[dict]:
    words = set(goal.lower().split())
    found = []
    for shelf in catalog["shelves"]:
        title = shelf["title"].lower()
        if words & set(title.split()) or shelf["id"] in words:
            found.append(shelf)
    return found


def missing_shelves(catalog: dict, goal: str, recorded: list[str]) -> list[str]:
    needed = [shelf["id"] for shelf in hits(catalog, goal)]
    return [shelf_id for shelf_id in needed if shelf_id not in recorded]


def add_term(catalog: dict, term: str, meaning: str) -> None:
    if term in catalog["terms"]:
        raise ValueError(f"{term} is already {catalog['terms'][term]}")
    catalog["terms"][term] = meaning


def add_component(catalog: dict, job: str, path: str) -> None:
    if job in catalog["components"]:
        raise ValueError(f"{job} is already {catalog['components'][job]}")
    catalog["components"][job] = path
