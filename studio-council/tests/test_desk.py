from tests.live_http import Running

ROWS = [
    {"id": "m1", "token": "reorder", "body": "Reorder before the count hits zero."},
    {"id": "m2", "token": "ship-blind", "body": "Ship without a test."},
]


def test_a_stored_row_is_quoted_and_a_choice_goes_to_council():
    with Running() as api:
        quoted, body = api.post("/v1/desk", {"question": "When should we reorder stock?", "rows": ROWS, "wrong": ["Ship without a test."]})
        choice, council = api.post("/v1/desk", {"question": "Should we email or slack the barn?", "rows": ROWS, "wrong": []})
        stopped, detail = api.post("/v1/desk", {"question": "Can we ship-blind this week?", "rows": ROWS, "wrong": ["Ship without a test."]})
    assert quoted == 200 and body["council"] is False and body["quoted"] == ROWS[0]["body"]
    assert choice == 200 and council["council"] is True and council["quoted"] == ""
    assert stopped == 422 and detail["error"] == "stopped"
