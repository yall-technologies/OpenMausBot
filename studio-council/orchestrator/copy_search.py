"""Search every place a copied line could live."""

from pathlib import Path

from orchestrator.db.copy_io import memory_hits, playbook_hits, procedure_hits, route_hits

PLACES = ("control", "souls", "briefs", "playbooks", "procedures", "organizational_memory", "routes", "specs")


def search(conn, root: Path, words: str) -> list[dict]:
    if not words.strip():
        raise ValueError("the sweep needs the words")
    hits = []
    for folder, place in (
        (root / "control", "control"),
        (root / "control" / "souls", "souls"),
        (root / "control" / "briefs", "briefs"),
        (root / "docs", "specs"),
    ):
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*")):
            if path.is_file() and words in path.read_text(errors="ignore"):
                hits.append({"place": place, "ref": str(path.relative_to(root))})
    for ref in memory_hits(conn, words):
        hits.append({"place": "organizational_memory", "ref": ref})
    for ref in playbook_hits(conn, words):
        hits.append({"place": "playbooks", "ref": ref})
    for ref in procedure_hits(conn, words):
        hits.append({"place": "procedures", "ref": ref})
    for ref in route_hits(conn, words):
        hits.append({"place": "routes", "ref": ref})
    return hits
