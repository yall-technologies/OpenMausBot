from tests.live_http import Running

RECORD = {
    "elite": "E-14 helps the proof",
    "edges": ["engineering", "growth"],
    "method": "scenarios",
    "verdict": "pass",
    "changes_number": True,
}


def test_stress_record_edges_and_a_failed_verdict():
    with Running() as api:
        bare, refused = api.post("/v1/stress", {"idea": "new-table", "record": None, "touched": ["engineering"]})
        elite, missing_elite = api.post("/v1/stress", {"idea": "elite-gap", "record": {**RECORD, "elite": ""}, "touched": ["engineering", "growth"]})
        edge, left = api.post("/v1/stress", {"idea": "new-table", "record": {**RECORD, "edges": ["engineering"]}, "touched": ["engineering", "growth"]})
        failed, held = api.post("/v1/stress", {"idea": "new-table", "record": {**RECORD, "verdict": "fail", "reason": "splits the rows"}, "touched": ["engineering", "growth"]})
        repeat, again = api.post("/v1/stress", {"idea": "new-table", "record": RECORD, "touched": ["engineering", "growth"]})
        thin, scenario = api.post("/v1/stress", {"idea": "other", "record": {**RECORD, "method": "opinion"}, "touched": ["engineering", "growth"]})
        ok, delivered = api.post("/v1/stress", {"idea": "reuse-column", "record": RECORD, "touched": ["engineering", "growth"]})
    assert bare == 422 and refused["error"] == "refused"
    assert elite == 422 and missing_elite["error"] == "elite"
    assert edge == 422 and left["error"] == "growth"
    assert failed == 200 and held["delivered"] is False and held["research"] is True
    assert repeat == 422 and again["error"] == "repeat"
    assert thin == 422 and scenario["error"] == "scenario"
    assert ok == 200 and delivered["delivered"] is True
