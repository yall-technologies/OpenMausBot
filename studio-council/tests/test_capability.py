from orchestrator.capability import validate_card, validate_words
from tests.live_http import Running


def test_a_missing_ability_returns_a_plan_and_is_not_asked_twice():
    with Running() as api:
        first, body = api.post("/v1/capabilities", {"name": "send-a-fax"})
        second, again = api.post("/v1/capabilities", {"name": "send-a-fax"})
        proved, ready = api.post("/v1/capabilities", {"name": "send-a-fax", "prove": True, "passed": False})
        opened, broken = api.post("/v1/capabilities", {"name": "send-a-fax", "weekly": True, "passed": False})
        opened_again, same = api.post("/v1/capabilities", {"name": "send-a-fax", "weekly": True, "passed": False})
        cards = api.httpd.app["conn"].execute("SELECT position, title FROM setup_cards ORDER BY position").fetchall()
    try:
        validate_card({"steps": [{"action": "Open Terminal and paste this", "typed": True}], "minutes": 5})
        two = False
    except Exception as exc:
        two = "two actions" in str(exc)
    try:
        validate_card({"steps": [{"action": "Paste the command", "typed": True, "paste": ""}], "minutes": 5})
        paste = False
    except Exception as exc:
        paste = "paste" in str(exc)
    try:
        validate_words("I can't do that.", {})
        refusal = False
    except Exception:
        refusal = True
    assert first == 200 and body["ask_owner"] is True and len(body["plan"]["ways"]) >= 2
    assert "can't" not in body["text"].lower()
    assert second == 200 and again["ask_owner"] is False
    assert proved == 200 and ready["status"] != "ready"
    assert opened == 200 and opened_again == 200 and broken["broken"] == same["broken"]
    assert two and paste and refusal
    assert [row[0] for row in cards] == list(range(1, 11))
    assert [row[1] for row in cards] == [
        "Text the Owner",
        "GitHub pull-request rights on one repo",
        "PostHog read key",
        "Uptime monitor",
        "Error tracker",
        "Email DNS records",
        "Support inbox",
        "Vault and one service account",
        "Payment account and restricted key",
        "Accounting invite",
    ]
