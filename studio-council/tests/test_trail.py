from tests.live_http import Running


def test_trail_matches_the_dispatch_rows():
    with Running() as api:
        status, body = api.post("/v1/trail", {"item_id": "42", "bots": ["ceo", "product", "engineering", "hands", "inspector"]})
        bots = [row[0] for row in api.httpd.app["conn"].execute("SELECT bot FROM dispatches WHERE item_id = '42' ORDER BY seq").fetchall()]
    assert status == 200
    assert body["line"] == "Trail: " + ", ".join(bots) + ", item 42"
