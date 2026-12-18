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


def test_preview_holds_a_note_and_loops(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        refused = call(base, "POST", "/api/preview/open", {
            "release": "rel-early", "journeys": ["feed", "list", "pay"], "now": NOW,
        })
        assert refused[0] == 400 and "inspector" in refused[1]["error"]
        opened = call(base, "POST", "/api/preview/open", {
            "release": "rel-1", "journeys": ["feed", "list", "pay"], "verdict_at": NOW, "now": NOW,
        })[1]
        assert [row["name"] for row in opened["lines"]] == ["feed", "list", "pay"]
        assert opened["state"] == "held" and opened["before_deploy"] is True
        yes = call(base, "POST", "/api/preview/answer", {
            "release": "rel-1", "name": "feed", "kind": "yes", "now": NOW,
        })[1]
        typed = call(base, "POST", "/api/preview/answer", {
            "release": "rel-1", "name": "list", "kind": "note", "note": "the prices are wrong", "now": NOW,
        })[1]
        spoken = call(base, "POST", "/api/preview/answer", {
            "release": "rel-1", "name": "pay", "kind": "spoken", "note": "say the total aloud", "now": NOW,
        })[1]
        assert {row["answer"] for row in spoken["lines"]} == {"yes", "note", "spoken"}
        notes = [row for row in spoken["lines"] if row["item_id"]]
        assert len(notes) == 2 and spoken["state"] == "held"
        assert any("preview note on list" in row["text"] for row in studio.inbox.items())
        still = call(base, "POST", "/api/preview/close", {
            "release": "rel-1", "item": notes[0]["item_id"], "proof_ref": "shot-1",
            "proof_by": "ada", "worker": "builder", "now": NOW,
        })[1]
        assert still["state"] == "held" and still["round"] == 1
        other = next(row for row in notes if row["item_id"] != notes[0]["item_id"])
        nxt = call(base, "POST", "/api/preview/close", {
            "release": "rel-1", "item": other["item_id"], "proof_ref": "shot-2",
            "proof_by": "ada", "worker": "builder", "now": NOW,
        })[1]
        assert nxt["round"] == 2 and {row["name"] for row in nxt["lines"]} == {"list", "pay"}
        call(base, "POST", "/api/preview/answer", {"release": "rel-1", "name": "list", "kind": "yes", "now": NOW})
        done = call(base, "POST", "/api/preview/answer", {
            "release": "rel-1", "name": "pay", "kind": "yes", "now": NOW,
        })[1]
        assert done["state"] == "released" and done["before_deploy"] is False
        clean = call(base, "POST", "/api/preview/open", {
            "release": "rel-yes", "journeys": ["feed", "list", "pay"], "verdict_at": NOW, "now": NOW,
        })[1]
        for name in ("feed", "list", "pay"):
            clean = call(base, "POST", "/api/preview/answer", {
                "release": "rel-yes", "name": name, "kind": "yes", "now": NOW,
            })[1]
        assert clean["state"] == "released"
        quiet = call(base, "POST", "/api/preview/open", {
            "release": "rel-quiet", "journeys": ["feed"], "verdict_at": NOW, "now": NOW,
        })[1]
        assert quiet["state"] == "held"
        later = call(base, "GET", "/api/preview?release=rel-quiet&now=2026-12-18T15:00:00")[1]
        assert later["state"] == "not_walked" and later["mark"] == "not walked"
        one = call(base, "POST", "/api/preview/open", {
            "release": "rel-one", "journeys": ["feed", "list"], "verdict_at": NOW, "now": NOW,
        })[1]
        call(base, "POST", "/api/preview/answer", {"release": "rel-one", "name": "feed", "kind": "yes", "now": NOW})
        noted = call(base, "POST", "/api/preview/answer", {
            "release": "rel-one", "name": "list", "kind": "note", "note": "show the date", "now": NOW,
        })[1]
        assert noted["state"] == "held" and noted["round"] == 1
        item = next(row["item_id"] for row in noted["lines"] if row["name"] == "list")
        second = call(base, "POST", "/api/preview/close", {
            "release": "rel-one", "item": item, "proof_ref": "shot-3",
            "proof_by": "ada", "worker": "builder", "now": NOW,
        })[1]
        assert second["round"] == 2 and [row["name"] for row in second["lines"]] == ["list"]
        finished = call(base, "POST", "/api/preview/answer", {
            "release": "rel-one", "name": "list", "kind": "yes", "now": NOW,
        })[1]
        assert finished["state"] == "released"
    finally:
        httpd.shutdown()
