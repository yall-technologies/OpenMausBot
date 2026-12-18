from tests.live_http import Running


def test_incident_budget_retention_and_two_scope_cuts():
    with Running() as api:
        status, body = api.post("/v1/priority", {"items": [
            {"id": "traffic", "kind": "traffic", "score": 9},
            {"id": "ten", "kind": "first-ten", "score": 1},
            {"id": "keep", "kind": "retention", "score": 1},
            {"id": "budget", "kind": "budget", "score": 1},
            {"id": "incident", "kind": "incident", "score": 1},
            {"id": "flow", "kind": "flow", "score": 9},
        ]})
        line, report = api.post("/v1/priority", {"cuts": [
            {"name": "the launch check", "kind": "check"},
            {"name": "the ads lane", "kind": "scope"},
            {"name": "the extra screen", "kind": "scope"},
        ]})
    order = body["order"]
    assert status == 200
    assert order.index("incident") < order.index("budget") < order.index("keep")
    assert order.index("keep") < order.index("flow")
    assert order.index("ten") < order.index("traffic")
    assert line == 200 and report["line"] == "Cut the ads lane and the extra screen."
    assert "check" not in report["line"]
