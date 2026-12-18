"""One registry list feeds the menu, the launcher, and the host rewrite."""

import json
from pathlib import Path

FIELDS = ("slug", "title", "icon", "route", "nav", "featureFlag", "tables")


def load(path: Path) -> list[dict]:
    rows = json.loads(path.read_text())
    for row in rows:
        missing = [field for field in FIELDS if field not in row]
        if missing:
            raise ValueError(f"{row.get('slug', 'entry')} missing {missing}")
        nav = row["nav"]
        if not {"label", "order", "who"} <= set(nav):
            raise ValueError(f"{row['slug']} nav needs label, order, and who")
        if row["route"] != f"/{row['slug']}":
            raise ValueError(f"{row['slug']} route must be /{row['slug']}")
        if "adds_to" not in row:
            raise ValueError(f"{row['slug']} needs adds_to")
    return rows


def surfaces(rows: list[dict]) -> dict:
    slugs = [row["slug"] for row in rows]
    return {"menu": list(slugs), "launcher": list(slugs), "rewrite": [row["slug"] for row in rows if row.get("subdomain")]}


def folder_mismatches(root: Path, rows: list[dict]) -> dict:
    app = root / "app" / "(app)"
    folders = {path.name for path in app.iterdir() if path.is_dir()} if app.is_dir() else set()
    slugs = {row["slug"] for row in rows}
    return {"folder_without_entry": sorted(folders - slugs), "entry_without_folder": sorted(slugs - folders)}
