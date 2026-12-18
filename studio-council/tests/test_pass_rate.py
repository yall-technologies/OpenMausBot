from tests.live_http import Running


def test_pass_rate_comes_back_from_one_query():
    with Running() as api:
        status, body = api.post("/v1/pass-rate", {"seat": "27", "kind": "stock", "samples": [
            {"seat": "27", "kind": "stock", "passed": 1},
            {"seat": "27", "kind": "stock", "passed": 1},
            {"seat": "27", "kind": "stock", "passed": 0},
            {"seat": "28", "kind": "stock", "passed": 0},
        ]})
    assert status == 200
    assert body["seat"] == "27" and body["kind"] == "stock" and abs(body["rate"] - 2 / 3) < 1e-9
