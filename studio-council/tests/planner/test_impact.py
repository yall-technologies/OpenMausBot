from tests.live_http import Running


def test_impact_ranks_the_ability_that_unblocks_more():
    with Running() as api:
        loaded, first = api.post("/v1/impact", {"load": True})
        again, second = api.post("/v1/impact", {"load": True})
        status, body = api.post("/v1/impact", {})
        refused, detail = api.post("/v1/impact", {"text": "Ship notify first.", "waits": "growth", "date": "2026-12-20"})
        decided, row = api.post("/v1/impact", {"text": "Ship notify first. who waits: growth.", "waits": "growth", "date": "2026-12-20"})
    ranking = body["ranking"]
    assert loaded == 200 and first["added"] == 4
    assert again == 200 and second["added"] == 0
    assert status == 200
    assert ranking[0]["ability"] == "notify" and ranking[0]["score"] == 3
    assert ranking[1]["ability"] == "export" and ranking[1]["score"] == 1
    assert refused == 422 and "who waits" in detail["error"]
    assert decided == 200 and row["who_waits"] == "growth" and row["date"] == "2026-12-20"
