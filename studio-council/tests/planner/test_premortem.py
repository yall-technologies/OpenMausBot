from tests.live_http import Running

CAUSES = [
    {"cause": "the table already exists", "detect": "a failing reuse check", "fix": "add the column"},
    {"cause": "the count is stale", "detect": "two different counts", "fix": "read once"},
    {"cause": "the notice fires twice", "detect": "two rows", "fix": "one unique key"},
]


def test_a_plan_without_three_causes_is_not_final():
    with Running() as api:
        missing, detail = api.post("/v1/plans/premortem", {"plan": {"premortem": CAUSES[:2]}})
        status, body = api.post("/v1/plans/premortem", {"plan": {"premortem": CAUSES}})
    assert missing == 422 and detail["error"] == "not final"
    assert status == 200 and body["final"] is True
    assert body["plan_b"] == "add the column"
    assert body["buffer"] == "the table already exists"
