from tests.live_http import Running


def test_moves_kpi_tie_break_unknown_and_the_chain():
    with Running() as api:
        missing, detail = api.post("/v1/kpi", {"item": {"kind": "build"}})
        incident, ok = api.post("/v1/kpi", {"item": {"kind": "incident"}, "items": [
            {"id": "plain", "score": 10, "reaches_red": False},
            {"id": "red", "score": 9.5, "reaches_red": True},
        ], "call": "this moves activation, which moves paid conversion", "child": "activation", "parent": "paid conversion"})
        bare, chain = api.post("/v1/kpi", {"item": {"kind": "fix"}, "call": "ship it", "child": "activation", "parent": "paid conversion"})
        try:
            api.httpd.app["conn"].execute(
                "INSERT INTO kpi_values (node_id, as_of, value, colour, source_ref, capability_id) VALUES ('ret-keep', '2026-12-18', 'UNKNOWN', 'red', '', NULL)"
            )
            unknown = "stored"
        except Exception as exc:
            unknown = str(exc)
    assert missing == 422 and "moves_kpi" in detail["error"]
    assert incident == 200 and ok["ranked"][0] == "red"
    assert bare == 422 and "chain" in chain["error"]
    assert "CHECK" in unknown or "constraint" in unknown.lower()
