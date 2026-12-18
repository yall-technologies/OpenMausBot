from pathlib import Path

from orchestrator.memory_steward import StewardError, restore
from orchestrator.memory_steward import merge_similar as run
from tests.live_http import Running


def test_duplicates_archive_and_a_hidden_owner_decision_rolls_back():
    with Running() as api:
        conn = api.httpd.app["conn"]
        first = api.post("/v1/memory", {
            "title": "Steward copy", "body": "duplicate lantern row for the steward",
            "workspace": "recall", "trust": "unproven", "kind": "lesson",
        })
        second = api.post("/v1/memory", {
            "title": "Steward copy", "body": "duplicate lantern row for the steward",
            "workspace": "recall", "trust": "unproven", "kind": "lesson",
        })
        assert first[0] == 200 and second[0] == 200
        result = run(conn)
        archived = conn.execute(
            "SELECT body FROM memory_archive WHERE id IN (?, ?)",
            (first[1]["id"], second[1]["id"]),
        ).fetchall()
        current = conn.execute(
            "SELECT count(*) FROM organizational_memory WHERE title = 'Steward copy' AND superseded_by IS NULL"
        ).fetchone()[0]
        brought = restore(conn, first[1]["id"])
        owner = api.post("/v1/memory", {
            "title": "Owner copy", "body": "owner lantern decision text",
            "workspace": "recall", "trust": "proven", "kind": "owner_decision",
        })
        twin = api.post("/v1/memory", {
            "title": "Owner copy", "body": "owner lantern decision text",
            "workspace": "recall", "trust": "unproven", "kind": "lesson",
        })
        before = conn.execute("SELECT count(*) FROM organizational_memory").fetchone()[0]
        try:
            run(conn)
            raised = False
        except StewardError:
            raised = True
        after = conn.execute("SELECT count(*) FROM organizational_memory").fetchone()[0]
    assert result["merged"] >= 1
    assert len(archived) == 2
    assert {row[0] for row in archived} == {"duplicate lantern row for the steward"}
    assert current == 1
    assert brought["body"] == "duplicate lantern row for the steward"
    assert owner[0] == 200 and twin[0] == 200
    assert raised
    assert before == after


def test_memory_tables_are_not_deleted():
    root = Path(__file__).resolve().parents[1]
    offenders = []
    for path in root.rglob("*"):
        if "tests" in path.parts or path.suffix not in {".py", ".sql", ".js"}:
            continue
        text = path.read_text(errors="ignore")
        for marker in ("DELETE FROM organizational_memory", "DELETE FROM memory_fts", "DELETE FROM memory_versions", "INSERT INTO organizational_memory"):
            if marker not in text:
                continue
            if marker.startswith("INSERT") and ("db" in path.parts or path.suffix != ".py"):
                continue
            offenders.append(f"{path}:{marker}")
    assert offenders == []
