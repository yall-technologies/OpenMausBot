from orchestrator.splitter import SplitError, keep_misread, split_message
from tests.live_http import Running


def test_kinds_complaints_and_orphans():
    with Running() as api:
        status, body = api.post("/v1/split", {"text": "Build the stock page. For example, the old barn used a notebook. Check it and show where the count is wrong. I hate the empty screen."})
        assert status == 200, body
        kinds = {piece["kind"] for piece in body["pieces"]}
        story = next(piece for piece in body["pieces"] if piece["kind"] == "story")
        complaint = next(piece for piece in body["pieces"] if piece["kind"] == "complaint")
        again, second = api.post("/v1/split", {"text": "I hate the empty screen."})
        misread = keep_misread(api.httpd.app["conn"], "Build the stock page.")
        misread_again = keep_misread(api.httpd.app["conn"], "Build the stock page.")
        try:
            split_message(api.httpd.app["conn"], "The barn is fine. Build the stock page.")
            orphan = None
        except SplitError as exc:
            orphan = exc
    assert kinds == {"order", "story", "audit_ask", "complaint"}
    assert story["starts_work"] is False
    assert complaint["times"] == 1
    assert again == 200 and second["pieces"][0]["times"] == 2 and second["pieces"][0]["fix_id"]
    assert misread["times"] == 1 and misread_again["times"] == 2 and misread_again["fix_id"]
    assert orphan is not None and orphan.calls["small"] == 1 and orphan.calls["cloud"] == 1
