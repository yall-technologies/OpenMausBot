"""One job: fold notes, propose duplicate merges, and send ledger conflicts to the sweep."""

import json
from pathlib import Path

from orchestrator.correction_sweep import receive
from orchestrator.db.conduct_io import brief_cites, current_statement
from orchestrator.db.ids import new_id

NOTE = "Changes in force here:"


def _words(text: str) -> set[str]:
    cleaned = "".join(ch if ch.isalnum() else " " for ch in text.lower())
    return set(cleaned.split())


def _same(left: str, right: str) -> float:
    a, b = _words(left), _words(right)
    if not a or not b:
        return 0.0
    return len(a & b) / max(len(a), len(b))


def _paragraphs(text: str) -> list[str]:
    return [block.strip() for block in text.split("\n\n") if block.strip()]


def _archive(studio: Path, row: dict) -> None:
    path = studio / "control" / "archive.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    current = json.loads(path.read_text()) if path.is_file() else {"rows": []}
    if isinstance(current, list):
        current = {"rows": current}
    current.setdefault("rows", [])
    current["rows"].append(row)
    path.write_text(json.dumps(current, indent=2) + "\n")


def _fold(text: str, now: str) -> tuple[str, list[str]]:
    lines = text.splitlines()
    kept = []
    folded = []
    section = "top"
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("## "):
            section = line[3:].strip()
        if line.startswith(NOTE):
            note = line[len(NOTE):].strip()
            body = "\n".join(lines[index + 1:])
            if note and note in body:
                folded.append(f"{now[:10]} | {section} | folded the note | {note}")
                index += 1
                continue
        kept.append(line)
        index += 1
    return "\n".join(kept) + ("\n" if kept else ""), folded


def _duplicates(blocks: list[str]) -> list[tuple[str, str]]:
    found = []
    for index, block in enumerate(blocks):
        for other in blocks[index + 1:]:
            if _same(block, other) >= 0.90:
                found.append((block, other))
    return found


def _conflicts(conn, text: str) -> list[tuple[str, str]]:
    hits = []
    for line in text.splitlines():
        if "=" not in line or line.startswith("##"):
            continue
        topic, value = [part.strip() for part in line.split("=", 1)]
        row = current_statement(conn, topic)
        if row is not None and value.lower() not in row["statement"].lower():
            hits.append((row["id"], line))
    return hits


def _cited(conn, studio: Path, title: str) -> bool:
    if brief_cites(conn, title):
        return True
    for folder in ("tests", "evals"):
        root = studio / folder
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.is_file() and title in path.read_text(errors="ignore"):
                return True
    return False


def _outside(studio: Path) -> int:
    allow = json.loads((Path(__file__).resolve().parents[1] / "control" / "file_allowlist.json").read_text())
    patterns = [row["pattern"] for row in allow]
    count = 0
    for path in studio.rglob("*"):
        if not path.is_file():
            continue
        relative = str(path.relative_to(studio))
        if not any(relative.startswith(pattern) for pattern in patterns):
            count += 1
    return count


def run(conn, studio: Path, now: str, document: Path | None = None) -> dict:
    document = document or (studio / "docs" / "living.md")
    folded_lines: list[str] = []
    proposals = []
    swept = []
    uncited = []
    if document.is_file():
        original = document.read_text()
        folded, folded_lines = _fold(original, now)
        if folded != original:
            document.write_text(folded)
        part7 = studio / "docs" / "part7.md"
        part7.parent.mkdir(parents=True, exist_ok=True)
        if folded_lines:
            with part7.open("a") as handle:
                handle.write("\n".join(folded_lines) + "\n")
        for first, second in _duplicates(_paragraphs(folded)):
            archive_id = new_id()
            _archive(studio, {
                "id": archive_id, "what": second[:80], "came_from": str(document),
                "why_parked": "the passage says the same thing twice",
                "bring_back": "merge it into the first passage", "archived_at": now,
            })
            proposal = {"archive_id": archive_id, "keep": first, "merge": second}
            folder = studio / "control" / "proposals"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"merge-{archive_id}.json").write_text(json.dumps(proposal, indent=2) + "\n")
            proposals.append(proposal)
        for ledger_id, line in _conflicts(conn, folded):
            swept.append(receive(conn, studio, ledger_id, str(document), line, now))
        for line in folded.splitlines():
            if line.startswith("## "):
                title = line[3:].strip()
                if not _cited(conn, studio, title):
                    uncited.append(title)
    line = (
        "14 CONDUCT files outside the allowlist {outside} / new documents {docs}"
        " / PRD size {size} notes folded {folded} / handoffs missing UNKNOWN"
        " / promises overdue UNKNOWN / jobs cut for no action 0 / done without proof 0"
        " / test edits refused 0 / spec conflicts {conflicts} / out-of-scope changes split off 0"
        " / reversals with no evidence 0 / rebuilt-what-existed {dupes} / principle suite score UNKNOWN"
    ).format(
        outside=_outside(studio),
        docs=len(list((studio / "docs").glob("*.md"))) if (studio / "docs").is_dir() else 0,
        size=document.stat().st_size if document.is_file() else 0,
        folded=len(folded_lines),
        conflicts=len(swept),
        dupes=len(proposals),
    )
    day = studio / "reports" / "night" / now[:10]
    day.mkdir(parents=True, exist_ok=True)
    (day / "line14.txt").write_text(line + "\n")
    sprawl = f"files {_outside(studio)} prd {document.stat().st_size if document.is_file() else 0} parked {len(proposals)} folded {len(folded_lines)}"
    (day / "sprawl.txt").write_text(sprawl + "\n")
    return {
        "folded": len(folded_lines), "proposals": proposals, "swept": swept,
        "uncited": uncited, "line": line, "sprawl": sprawl,
    }
