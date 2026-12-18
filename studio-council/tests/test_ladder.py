from tests.live_http import Running


def test_the_drill_answers_five_levels_and_links_every_gap():
    with Running() as api:
        status, body = api.post("/v1/ladder", {})
    assert status == 200
    assert body["levels"] == ["L1", "L2", "L3", "L4", "L5"]
    assert "playbook" not in body["text"] or "council-json" in body["text"]
    assert body["text"].count("Missing:") == 5
