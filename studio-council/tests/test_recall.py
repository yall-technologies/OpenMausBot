import hashlib
import json
import subprocess
from pathlib import Path

from orchestrator.brief_compiler import compile_brief
from orchestrator.brief_examples import OWNER_B46, judgments
from orchestrator.memory_recall import query_text
from orchestrator.memory_store import document_text, reembed
from orchestrator.situation_view import build_situation
from tests.live_http import Running

GOLDEN = Path(__file__).parent / "fixtures" / "recall_golden.json"


def test_golden_questions_and_the_read_only_tool():
    rows = json.loads(GOLDEN.read_text())
    with Running() as api:
        expected = {}
        for row in rows:
            status, body = api.post("/v1/memory", row)
            assert status == 200, body
            expected[row["question"]] = body["id"]
        status, body = api.post("/v1/memory", {
            "title": "Quarantine",
            "body": "token99lantern is poisoned and must stay out.",
            "workspace": "recall",
            "trust": "quarantined",
        })
        poisoned = body["id"]
        hits = 0
        for row in rows:
            status, found = api.post("/v1/recall", {"question": row["question"], "workspace": "recall"})
            assert status == 200
            ids = [item["id"] for item in found["results"]]
            assert len(ids) <= 5
            assert poisoned not in ids
            hits += expected[row["question"]] in ids
        db = api.httpd.app["db"]
        before = hashlib.sha256(Path(db).read_bytes()).hexdigest()
        completed = subprocess.run(
            ["python3", "bin/recall", "--db", db, "--workspace", "recall", rows[0]["question"]],
            cwd=Path(__file__).parents[1], capture_output=True, text=True, check=False,
        )
        after = hashlib.sha256(Path(db).read_bytes()).hexdigest()
    assert hits >= 16
    assert completed.returncode == 0
    assert expected[rows[0]["question"]] in completed.stdout
    assert before == after


def test_meaning_search_skips_a_different_embedding_model():
    with Running() as api:
        old = api.post("/v1/memory", {
            "title": "old model", "body": "alpha marker row", "workspace": "recall",
            "embedding": [1.0, 0.0], "embedding_model": "older-embed", "trust": "proven",
        })
        current = api.post("/v1/memory", {
            "title": "current model", "body": "beta marker row", "workspace": "recall",
            "embedding": [0.0, 1.0], "embedding_model": "nomic-embed-text", "trust": "unproven",
        })
        status, found = api.post("/v1/recall", {
            "question": "which direction is nearest",
            "workspace": "recall",
            "embedding": [1.0, 0.0],
        })
    ids = [item["id"] for item in found["results"]]
    assert status == 200
    assert current[1]["id"] in ids
    assert old[1]["id"] not in ids


def test_a_compiled_brief_stores_the_recalled_ids():
    with Running() as api:
        status, stored = api.post("/v1/memory", {
            "title": "Reorder",
            "body": "Flag stock before it hits zero.",
            "workspace": "barn",
            "trust": "proven",
        })
        assert status == 200
        situation = build_situation(
            [{"title": "supplies", "status": "open"}],
            ["web/app/(app)/barn/page.tsx"],
            ["engineering -> growth"],
            ["root cause: page.tsx stock check"],
            "P80 Friday",
            "pass",
        )
        result = compile_brief(
            judgments("engineering"),
            owner_text=OWNER_B46,
            worktree=Path(api.httpd.app["work_root"]) / "demo",
            milestone="m-recall",
            conn=api.httpd.app["conn"],
            situation=situation,
            recall_ids=[stored["id"]],
            ledger_rows=[{"id": "L1", "quote": "know before the feed runs out"}],
        )
        row = api.httpd.app["conn"].execute(
            "SELECT memory_ids FROM briefs WHERE id = ?", (result["id"],)
        ).fetchone()
    assert json.loads(row[0]) == [stored["id"]]


def test_prefixes_trust_reembed_and_shard():
    assert document_text("hay").startswith("search_document: ")
    assert query_text("hay").startswith("search_query: ")
    with Running() as api:
        refused, detail = api.post("/v1/memory", {"title": "bad", "body": "bad", "trust": "guessed"})
        stale, row = api.post("/v1/memory", {
            "title": "stale embed", "body": "rewrite this vector", "workspace": "recall",
            "embedding": [1.0, 0.0], "embedding_model": "older-embed", "trust": "unproven",
        })
        seen = []

        def embed(text):
            seen.append(text)
            return [0.2, 0.4]

        changed = reembed(api.httpd.app["conn"], "nomic-embed-text", embed)
        model = api.httpd.app["conn"].execute(
            "SELECT embedding_model FROM organizational_memory WHERE id = ?", (row["id"],)
        ).fetchone()[0]
        other = api.post("/v1/memory", {
            "title": "other barn", "body": "shared job note", "workspace": "other",
            "role": "engineering", "task_kind": "stock", "trust": "proven",
        })
        same = api.post("/v1/recall", {
            "question": "shared job note", "workspace": "recall",
            "role": "engineering", "task_kind": "stock",
        })
        blocked = api.post("/v1/recall", {"question": "shared job note", "workspace": "recall"})
    assert refused == 422 and "trust" in detail["error"]
    assert stale == 200 and changed >= 1
    assert seen[0].startswith("search_document: ")
    assert model == "nomic-embed-text"
    same_ids = [item["id"] for item in same[1]["results"]]
    blocked_ids = [item["id"] for item in blocked[1]["results"]]
    assert other[1]["id"] in same_ids
    assert other[1]["id"] not in blocked_ids
