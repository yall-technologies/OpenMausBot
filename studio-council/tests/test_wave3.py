"""Schedule pieces, grounding timings, preview, and work orders over HTTP."""

import json

from tests.test_inbox_live import NOW, boot, call

ORDER = {
    "milestone": "List hay",
    "reuse": [],
    "files": [{"path": "hay/page.tsx", "action": "create", "purpose": "list"}],
    "steps": ["draw the list"],
    "tests": [
        {"name": "empty", "file": "a.py", "command": "pytest a"},
        {"name": "one", "file": "b.py", "command": "pytest b"},
        {"name": "many", "file": "c.py", "command": "pytest c"},
    ],
    "done_when": "the list shows hay",
    "do_not_touch": [],
    "locked_tests": [],
    "self_test": "pytest",
    "plan_b": "split the page",
}


def test_schedule_piece_and_grounding(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        code, filed = call(base, "POST", "/api/messages", {
            "message_id": "m-when", "thread_id": "growth", "author": "owner", "source": "thread",
            "body": "[schedule] remind me Friday at 9", "now": NOW,
        })
        assert code == 200 and filed["routed"][0]["action"] == "schedule"
        row = call(base, "GET", "/api/schedules")[1][0]
        assert row["what"].startswith("remind me Friday")
        assert row["when_iso"] and row["who"] == "andy" and row["state"] == "armed"
        ground = call(base, "GET", "/api/grounding?message_id=m-when")[1]
        assert ground and ground[0]["seconds_to_receipt"] >= 0 and ground[0]["model_called"] == 0
        assert call(base, "POST", "/api/messages/m-when/started", {"minutes": 1.5})[0] == 200
        again = call(base, "GET", "/api/grounding?message_id=m-when")[1][0]
        assert again["minutes_to_started"] == 1.5
    finally:
        httpd.shutdown()


def test_mock_approval_does_not_skip_the_preview(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        straight = call(base, "POST", "/api/preview", {
            "journeys": ["find", "buy", "store"], "mock_approved": False,
        })[1]
        for journey in ("find", "buy", "store"):
            straight = call(base, "POST", "/api/preview/react", {
                "id": straight["id"], "journey": journey, "answer": "yes",
            })[1]
        assert straight["released"] is True
        opened = call(base, "POST", "/api/preview", {
            "journeys": ["find", "buy", "store"], "mock_approved": True,
        })[1]
        assert opened["mock_approved"] is True and opened["released"] is False
        assert len(opened["journeys"]) == 3
        call(base, "POST", "/api/preview/react", {"id": opened["id"], "journey": "find", "answer": "yes"})
        call(base, "POST", "/api/preview/react", {"id": opened["id"], "journey": "buy", "answer": "yes"})
        noted = call(base, "POST", "/api/preview/react", {
            "id": opened["id"], "journey": "store", "answer": "note", "note": "the price is wrong",
        })[1]
        assert noted["released"] is False and noted["round"] == 2
        assert [row["journey"] for row in noted["journeys"]] == ["store"]
        items = call(base, "GET", "/api/inbox")[1]
        assert any(row["text"] == "the price is wrong" for row in items)
        released = call(base, "POST", "/api/preview/react", {
            "id": opened["id"], "journey": "store", "answer": "yes",
        })[1]
        assert released["released"] is True
    finally:
        httpd.shutdown()


def test_work_order_needs_three_tests(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        short = json.loads(json.dumps(ORDER))
        short["tests"] = short["tests"][:2]
        assert call(base, "POST", "/api/work-orders", {"order": short, "now": NOW})[0] == 400
        assert call(base, "POST", "/api/work-orders", {"order": ORDER, "now": NOW})[0] == 201
    finally:
        httpd.shutdown()
