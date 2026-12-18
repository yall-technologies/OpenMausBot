from tests.live_http import Running


def test_a_session_needs_a_handoff_and_a_promise_is_watched():
    with Running() as api:
        refused, detail = api.post("/v1/sessions/close", {"session_id": "s1"})
        closed, body = api.post("/v1/sessions/close", {"session_id": "s1", "auto": True, "handoff": {
            "finished": "the brief", "proof_ids": "p1", "open_items": "the gate",
            "next_action": "run the gate", "owner_bot": "engineering",
        }})
        row = api.httpd.app["conn"].execute("SELECT auto, owner_bot FROM handoffs WHERE session_id = 's1'").fetchone()
        promised, commitment = api.post("/v1/commitments", {"text": "I'll send it in the morning.", "who": "office"})
        watched, raised = api.post("/v1/commitments/watch", {"now": "2999-01-01T00:00:00Z"})
    assert refused == 422 and "handoff" in detail["error"]
    assert closed == 200 and body["auto"] is True and row["auto"] == 1 and row["owner_bot"] == "engineering"
    assert promised == 200 and commitment["id"]
    assert watched == 200 and raised["overdue"] == 1
