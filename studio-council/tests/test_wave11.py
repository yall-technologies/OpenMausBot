"""Screen signals, a planted drop, and design trials."""

from orchestrator.db.signal_store import FOUR
from tests.test_inbox_live import NOW, boot, call, register


NUMBERS = {
    "journey_finished": 9,
    "dead_clicks": 1,
    "time_to_first_action": 2,
    "errors_shown": 0,
}


def test_signals_drop_and_trials(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        register(base, "haybarn", "alpha hay barn supplies")
        columns = call(base, "GET", "/api/signals/columns")[1]["columns"]
        names = [row["name"] for row in columns]
        pk = [row["name"] for row in columns if row["pk"]]
        assert names == ["app_slug", "screen", "metric", "period", "value", "source"]
        assert pk == ["app_slug", "screen", "metric", "period", "source"]
        posthog = call(base, "POST", "/api/signals/posthog", {
            "app": "haybarn", "screen": "barn", "numbers": {"journey_finished": 4},
        })[1]["rows"]
        assert posthog[0]["source"] == "posthog" and posthog[0]["value"] == 4
        audit = call(base, "POST", "/api/signals/audit", {
            "app": "haybarn", "screen": "barn", "violations": 2, "lighthouse": 0.8,
        })[1]["rows"]
        assert {row["source"] for row in audit} == {"audit"}
        journey = call(base, "POST", "/api/signals/journey", {
            "app": "haybarn", "screen": "barn", "numbers": NUMBERS,
        })[1]["rows"]
        assert {row["metric"] for row in journey} == set(FOUR)
        owner = call(base, "POST", "/api/signals/owner", {
            "app": "haybarn", "screen": "barn", "message": "the barn list is hard to read",
        })[1]["row"]
        assert owner["source"] == "owner" and owner["screen"] == "barn"
        night = call(base, "POST", "/api/signals/night", {
            "app": "haybarn", "screen": "barn", "numbers": NUMBERS,
        })[1]["rows"]
        assert {row["metric"] for row in night} == set(FOUR) and {row["source"] for row in night} == {"night"}
        assert call(base, "POST", "/api/signals/level", {"app": "haybarn", "screen": "barn", "level": 10})[0] == 200
        low = {"journey_finished": 1, "dead_clicks": 4, "time_to_first_action": 3, "errors_shown": 2}
        first = call(base, "POST", "/api/signals/drop", {"app": "haybarn", "screen": "barn", "numbers": low})[1]["item"]
        second = call(base, "POST", "/api/signals/drop", {"app": "haybarn", "screen": "barn", "numbers": low})[1]["item"]
        design = [row for row in studio.inbox.items() if "@design barn" in row["text"]]
        assert first and first == second and len(design) == 1
        worse = call(base, "POST", "/api/signals/trial", {
            "app": "haybarn", "screen": "barn", "screen_type": "list", "change": "tighter list",
            "before": 10, "after": 2, "shot": "shots/worse.png", "now": NOW,
        })[1]["trial"]
        assert worse["state"] == "undone" and worse["patterns"] == []
        kept = call(base, "POST", "/api/signals/trial", {
            "app": "haybarn", "screen": "barn", "screen_type": "list", "change": "bigger type",
            "before": 2, "after": 10, "shot": "shots/kept.png", "now": NOW,
        })[1]["trial"]
        assert kept["state"] == "kept"
        recalled = call(base, "GET", "/api/signals/recall?screen_type=list")[1]["patterns"]
        assert len(recalled) == 1 and recalled[0]["source_ref"] == "shots/kept.png" and recalled[0]["task_kind"] == "list"
        other = call(base, "GET", "/api/signals/recall?screen_type=form")[1]["patterns"]
        assert other == []
    finally:
        httpd.shutdown()
