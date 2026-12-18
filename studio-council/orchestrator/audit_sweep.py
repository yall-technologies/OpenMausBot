"""File confirmed findings as items, worst first, without writing the app tree."""

import hashlib
from pathlib import Path

from orchestrator.db.ids import new_id

RANK = {"Broken": 0, "Wrong": 1, "Polish": 2}


def tree_hash(folder: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(folder).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def file_findings(studio, findings: list[dict], at: str) -> list[str]:
    ordered = sorted(findings, key=lambda row: (RANK[row["severity"]], row["shot"]))
    ids = []
    with studio.unit.transaction():
        for row in ordered:
            item_id = new_id()
            studio.inbox.file_item(
                item_id, "plan",
                f"{row['severity']} {row['shot']} {row['screenshot']}",
                None, [f"audit:{row['shot']}"],
            )
            ids.append(item_id)
    return ids
