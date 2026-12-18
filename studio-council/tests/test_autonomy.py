from tests.live_http import Running


def test_the_ladder_checks_every_output_then_samples():
    with Running() as api:
        first, level1 = api.post("/v1/autonomy", {"level": 1, "index": 4, "clean": 0, "failures": 0, "failed": False})
        up, level2 = api.post("/v1/autonomy", {"level": 1, "index": 0, "clean": 4, "failures": 0, "failed": False})
        sample, sampled = api.post("/v1/autonomy", {"level": 2, "index": 1, "clean": 0, "failures": 0, "failed": False})
        back, returned = api.post("/v1/autonomy", {"level": 2, "index": 0, "clean": 3, "failures": 0, "failed": True})
        removed, report = api.post("/v1/autonomy", {"level": 1, "index": 0, "clean": 1, "failures": 1, "failed": True})
        same, gates = api.post("/v1/autonomy", {"level": 3, "index": 0, "clean": 0, "failures": 0, "failed": False})
    assert first == 200 and level1["check"] is True
    assert up == 200 and level2["next"]["level"] == 2
    assert sample == 200 and sampled["check"] is False
    assert back == 200 and returned["next"]["level"] == 1
    assert removed == 200 and report["next"]["archived"] is True and "daily" not in report["next"]["report"] or "first 5" in report["next"]["report"]
    assert same == 200 and gates["gates"] == level1["gates"]
