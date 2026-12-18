from orchestrator.claims import truth_version
from orchestrator.intent_check import read_intent
from tests.live_http import Running


def test_version_replacement_and_intent_fields():
    with Running() as api:
        status, body = api.post("/v1/claims", {"text": "Ship version 0.1.209 today."})
        older, old = api.post("/v1/statements", {"said_at": "12:55 AM", "body": "The back end is a separate service.", "locked": False})
        locked, held = api.post("/v1/statements", {"said_at": "12:40 AM", "body": "Keep the login.", "locked": True})
        replaced, row = api.post("/v1/statements", {"said_at": "1:04 AM", "body": "The back end stays in this app.", "old_id": old["id"]})
        stayed, still = api.post("/v1/statements", {"said_at": "1:10 AM", "body": "Move the login.", "old_id": held["id"]})
        guess, term = api.post("/v1/guesses", {"term": "widgetizer", "reading": "Andy reads this as the stock module."})
        intent = read_intent("I want stock shown. Make it sharp for members.", "in-9")
        frozen = api.httpd.app["conn"].execute("SELECT locked, replaced_by FROM statements WHERE id = ?", (held["id"],)).fetchone()
    assert status == 200
    assert "0.1.210" in body["work"] and "0.1.209" not in body["work"]
    assert body["follows"] == truth_version() == "0.1.210"
    assert "Gear 2" in body["gear2"]
    assert older == 200 and locked == 200
    assert replaced == 200 and old["id"] in row["gear2"] and "12:55 AM" in row["gear2"]
    assert stayed == 200 and still["flipped"] is False and frozen["replaced_by"] is None
    assert guess == 200 and term["reading"].startswith("Andy reads")
    for key in ("done_when", "first_look_by", "rank", "fixed", "free", "claims", "pulls_against", "targets"):
        assert intent[key] not in ("", None)
    assert intent["targets"]["account"] and intent["targets"]["machine"]
