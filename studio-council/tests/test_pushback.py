import hashlib
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.cloud_seats import chair_model
from orchestrator.router import hands_candidates
from tests.live_http import Running


def _reply(**over):
    body = {
        "used_memory": ["the inventory row"],
        "cites": ["page.tsx"],
        "refs": ["inventory table"],
        "position": "Keep the existing table.",
        "evidence": [{"source": "web/app/(app)/barn/page.tsx"}],
        "strongest_objection": "A second table splits the same rows.",
        "would_change_my_mind": "A column that cannot be added.",
    }
    body.update(over)
    return body


def test_empty_objection_is_refused():
    with Running() as api:
        status, body = api.post("/v1/replies", {"role": "architect", "reply": _reply(strongest_objection="")})
    assert status == 422
    assert "strongest_objection" in body["error"]


def test_architect_opens_with_no_when_the_preference_is_wrong():
    with Running() as api:
        status, body = api.post("/v1/preference", {
            "owner_text": "I want a new table because I think a new table is best",
            "table_exists": True,
        })
    assert status == 200
    assert body["architect"].startswith("No")
    assert len(body["experts"]) == 3
    assert all(item["name"] and item["source"] for item in body["experts"])
    assert body["neutral"]["stage1"].startswith("What is the best way")
    assert body["neutral"]["chairman"].startswith("I want")


def test_note_without_a_check_blocks_nothing():
    with Running() as api:
        status, body = api.post("/v1/objections", {
            "milestone": "m-note",
            "workspace": "barn",
            "claim": "the preference skips the existing table",
        })
        row = api.httpd.app["conn"].execute(
            "SELECT blocks FROM objection_notes WHERE milestone = 'm-note'"
        ).fetchone()
    assert status == 200
    assert body["blocked"] is False
    assert body["state"] == "pending"
    assert row[0] == 0


def test_failing_check_blocks_and_a_changed_lock_fails_the_gate():
    with Running() as api:
        root = Path(api.httpd.app["work_root"]) / "demo"
        target = root / "obj_check.py"
        target.write_text("print('locked')\n", encoding="utf-8")
        status, body = api.post("/v1/objections", {
            "milestone": "m-lock",
            "workspace": "barn",
            "claim": "the check must stay red until the table is reused",
            "test_file": "obj_check.py",
            "command": "python3 -c \"import sys; raise SystemExit(1)\"",
        })
        assert status == 200, body
        assert body["blocked"] is True
        assert body["state"] == "failed"
        target.write_text("print('changed')\n", encoding="utf-8")
        gate, refused = api.post("/v1/gates/locked", {
            "worktree": "demo", "milestone": "m-lock", "path": "obj_check.py",
        })
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        stored = api.httpd.app["conn"].execute(
            "SELECT sha256 FROM locked_tests WHERE milestone = 'm-lock'"
        ).fetchone()[0]
        check = api.httpd.app["conn"].execute(
            "SELECT command FROM checks WHERE milestone = 'm-lock'"
        ).fetchone()
        objection = api.httpd.app["conn"].execute(
            "SELECT trust FROM organizational_memory WHERE kind = 'true_objection'"
        ).fetchone()
    assert gate == 422
    assert "changed" in refused["error"]
    assert stored != digest
    assert check is not None
    assert objection[0] == "proven"


def test_stop_right_stands_and_hands_cannot_review():
    with Running() as api:
        status, body = api.post("/v1/objections", {
            "milestone": "m-stop",
            "workspace": "barn",
            "claim": "stop until the table is reused",
            "stop_right": True,
        })
        refused, detail = api.post("/v1/replies", {"role": "eng-exec", "reply": _reply()})
        override, stored = api.post("/v1/overrides", {
            "owner_words": "Use a new table anyway.",
            "council_case": "The inventory table already holds these rows.",
        })
        row = api.httpd.app["conn"].execute(
            "SELECT owner_words, council_case FROM owner_overrides"
        ).fetchone()
    assert status == 200 and body["blocked"] is True and body["state"] == "failed"
    assert refused == 422 and "review" in detail["error"]
    assert override == 200
    assert row[0].startswith("Use a new table")
    assert "inventory" in row[1]


def test_chairman_model_is_absent_from_hands_candidates():
    for council in COUNCILS:
        assert chair_model(council) not in hands_candidates(council)
        assert hands_candidates(council)
