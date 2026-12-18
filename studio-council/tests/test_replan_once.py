from tests.live_http import Running


def test_two_finishes_produce_one_plan():
    with Running() as api:
        first, one = api.post("/v1/replans", {"mission": "m1", "task": "a"})
        second, two = api.post("/v1/replans", {"mission": "m1", "task": "b"})
        third, still = api.post("/v1/replans", {"mission": "m1", "task": "c"})
    assert first == 200 and one["replans"] == 0
    assert second == 200 and two["finishes"] == 2 and two["replans"] == 1
    assert third == 200 and still["replans"] == 1
