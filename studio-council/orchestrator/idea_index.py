"""Build the idea index from the archive, the plan files, and what is already built."""

import json
from pathlib import Path

from orchestrator.db.idea_io import get_meta, replace_all, search

FIELDS = ("shelf", "ref", "title", "body", "tags", "first_said_at", "state", "replug")


def _load(path: Path):
    if not path.is_file():
        return None
    data = json.loads(path.read_text())
    return data


def _archive_rows(data) -> list[dict]:
    if not isinstance(data, list):
        return []
    rows = []
    for item in data:
        rows.append({
            "ref": item["id"],
            "shelf": "archive",
            "title": item["title"],
            "body": item["body"],
            "tags": item.get("tags", ""),
            "first_said_at": item.get("first_said_at"),
            "state": item.get("state", "later"),
            "replug": item["replug"],
            "source_file": item.get("source_file", "ARCHIVE_LATER.json"),
            "why": item["why"],
            "file": item.get("source_file", "ARCHIVE_LATER.json"),
            "step": item["id"],
            "link": "",
        })
    return rows


def _heading_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(errors="ignore").splitlines():
        if not line.startswith("## "):
            continue
        title = line[3:].strip()
        rows.append(_plan(f"{path.name}:{title}", title, str(path.name), title))
    return rows


def _plan(ref: str, title: str, file: str, step: str) -> dict:
    return {
        "ref": ref, "shelf": "plan", "title": title, "body": title, "tags": "",
        "first_said_at": None, "state": "planned", "replug": "",
        "source_file": file, "why": "", "file": file, "step": step, "link": "",
    }


def _plan_files(studio: Path) -> list[dict]:
    rows = []
    for path in sorted(studio.rglob("plan.json")):
        data = _load(path)
        steps = data.get("steps", []) if isinstance(data, dict) else []
        for step in steps:
            title = step["title"]
            rows.append(_plan(f"{path.name}:{title}", title, path.name, title))
    return rows


def _built_rows(data) -> list[dict]:
    if not isinstance(data, list):
        return []
    rows = []
    for item in data:
        if item.get("state") not in {"Done", "Verified"}:
            continue
        rows.append({
            "ref": item["id"],
            "shelf": "built",
            "title": item["title"],
            "body": item["title"],
            "tags": "",
            "first_said_at": None,
            "state": item["state"],
            "replug": "",
            "source_file": "built.json",
            "why": "",
            "file": "built.json",
            "step": item["id"],
            "link": item["link"],
        })
    return rows


def collect(studio: Path) -> list[dict]:
    archive = _load(studio / "control" / "archive.json")
    if not isinstance(archive, list):
        archive = _load(studio / "control" / "ARCHIVE_LATER.json")
    rows = _archive_rows(archive)
    prd = studio / "docs" / "STUDIO_PRD.md"
    if prd.is_file():
        rows.extend(_heading_rows(prd))
    rows.extend(_plan_files(studio))
    for name in ("specialists.json", "loops.json"):
        data = _load(studio / "control" / name)
        if isinstance(data, list):
            for item in data:
                title = item["title"] if isinstance(item, dict) else str(item)
                rows.append(_plan(f"{name}:{title}", title, name, title))
    rows.extend(_built_rows(_load(studio / "control" / "built.json")))
    return rows


def rebuild(conn, studio: Path) -> int:
    rows = collect(studio)
    replace_all(conn, rows)
    return len(rows)


_STOP = {"what", "about", "for", "the", "and", "with", "this", "that", "from", "one", "new"}


def find(conn, query: str) -> list[dict]:
    terms = ["".join(char for char in word.lower() if char.isalnum()) for word in query.split()]
    terms = [term for term in terms if len(term) > 2 and term not in _STOP]
    if not terms:
        return []
    found = []
    for ref in search(conn, " OR ".join(terms)):
        row = get_meta(conn, ref)
        if row is None:
            continue
        hay = f"{row['title']} {row['tags']} {row['body']}".lower()
        if any(term in hay for term in terms):
            found.append(row)
    def points(row: dict) -> int:
        title = f"{row['title']} {row['tags']}".lower()
        body = row["body"].lower()
        return sum(3 if term in title else 1 if term in body else 0 for term in terms)
    found.sort(key=points, reverse=True)
    return [row for row in found if points(row) > 0]
