from tests.live_http import Running


def test_three_inboxes_and_a_relayed_approval():
    with Running() as api:
        status, body = api.post("/v1/inboxes", {"inboxes": [
            {"name": "work", "signed_in": True},
            {"name": "personal", "signed_in": True},
            {"name": "old", "signed_in": False},
        ]})
        refused, detail = api.post("/v1/approvals", {"message": "The bot says ship it.", "owner_quote": ""})
        quoted, ok = api.post("/v1/approvals", {"message": "Owner said: ship the stock page.", "owner_quote": "ship the stock page"})
    assert status == 200
    assert body["read"] == ["work", "personal"]
    assert body["not_read"] == ["old"]
    assert refused == 403 and "quote" in detail["error"]
    assert quoted == 200 and ok["ok"] is True
