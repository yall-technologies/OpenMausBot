from tests.live_http import Running


def test_an_unlisted_file_is_a_proposal_and_drop_table_is_refused():
    with Running() as api:
        split, body = api.post("/v1/diff", {"files": ["web/app.tsx", "web/extra.tsx"], "expected": ["web/app.tsx"]})
        refused, detail = api.post("/v1/diff", {"files": ["db.sql"], "expected": ["db.sql"], "body": "DROP TABLE users"})
        scratch, allowed = api.post("/v1/diff", {"files": ["db.sql"], "expected": ["db.sql"], "body": "DROP TABLE users", "scratch": True})
    assert split == 200 and body["proposal"]["branch"].startswith("side/") and body["main"] == ["web/app.tsx"]
    assert refused == 422 and "DROP TABLE" in detail["error"]
    assert scratch == 200 and allowed["proposal"] is None
