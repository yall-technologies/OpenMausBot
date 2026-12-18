from tests.live_http import Running


def test_bulky_entries_become_references_before_the_summary():
    with Running() as api:
        early, same = api.post("/v1/shrink", {"used": 10, "window": 100, "entries": [{"id": "a", "bulky": True, "body": "full"}]})
        late, shrunk = api.post("/v1/shrink", {"used": 70, "window": 100, "entries": [{"id": "a", "bulky": True, "body": "full text"}], "reread": "a"})
    assert early == 200 and same["summary"] is None
    assert late == 200 and shrunk["entries"] == [{"ref": "a"}]
    assert shrunk["summary"].startswith("shrunk") and shrunk["body"] == "full text"
