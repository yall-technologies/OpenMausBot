"""Ideas panel, company panels, widgets, chaos faults, and harness speech."""

from orchestrator.db.mission_store import chaos_for
from orchestrator.first_grade import grade
from orchestrator.vision_triage import axe_problems
from orchestrator.visual_run import missing_shots
from orchestrator.widgets import missing_files
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call, register

TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]


def test_ideas_panels_span_and_widgets(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        register(base, "haybarn", "alpha hay barn supplies")
        assert call(base, "POST", "/api/ideas/fit", {"slug": "haybarn", "mission_fit": "feed the barn"})[0] == 200
        page = call(base, "GET", "/mission")[1].decode()
        assert "haybarn" in page and "mission fit feed the barn" in page and page.count("Local audit") >= 2
        call(base, "POST", "/api/mission/facts", {
            "now": NOW, "machine": [{"model": "kimi-k3.1-pro", "up": 1, "memory_mb": 8, "queue": 0}],
        })
        assert "Turn on harness" in call(base, "GET", "/mission")[1].decode()
        for heading in ("Company wheel", "Department", "Loops board", "Needs you", "Cause and effect", "Stage"):
            assert heading in page
        assert page.count("too much content") >= 6
        assert 'data-screen="header"' in page and 'data-state="too much content"' in page
        span = call(base, "POST", "/api/model-call", {
            "user": "ada", "limit": 3, "now": NOW, "text": "save the hay", "action": "saveHay",
            "event_id": "e1", "workspace": "haybarn", "milestone": "gate", "model": "kimi-k3.1-pro",
        })[1]["span"]
        assert span == {"event_id": "e1", "workspace": "haybarn", "milestone": "gate", "model": "kimi-k3.1-pro"}
        report = {"tags_run": TAGS, "violations": [], "screen": "mission"}
        assert axe_problems(report) == [] and grade(page) == []
        assert missing_shots(tmp_path / "empty", ["mission"], ["loading"], ["phone"]) == ["mission/loading/phone.png"]
        assert missing_files(ROOT) == []
        assert len(missing_files(tmp_path)) == 4
        assert call(base, "POST", "/api/widgets", {"item": "item-1", "switch": "0"})[1]["widgets"] == []
        shown = call(base, "POST", "/api/widgets", {"item": "item-1", "switch": "1"})[1]["widgets"]
        assert [row["widget"] for row in shown] == ["stage", "yes_no", "telemetry", "ripple"]
        yes = next(row for row in shown if row["widget"] == "yes_no")
        assert 'data-store="widget_answers"' in yes["html"] and 'data-action="yes"' in yes["html"]
        assert all(row["card"] and row["pin"]["pinned"] and row["html"].startswith("<") for row in shown)
        assert call(base, "POST", "/api/widgets", {"item": "item-1", "switch": "1", "answer": "yes"})[1]["answer"] == "yes"
        again = call(base, "GET", "/mission")[1].decode()
        assert "item-1 yes" in again
    finally:
        httpd.shutdown()


def test_chaos_harness_and_grade(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        import importlib.util

        def load_fault(name):
            spec = importlib.util.spec_from_file_location(name, ROOT / "tests" / "chaos" / f"{name}.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module

        run_database = load_fault("database").run
        run_third = load_fault("third_party").run
        run_slow = load_fault("slow").run
        run_session = load_fault("session").run
        assert run_database(studio)["message"] == "the database is unreachable"
        assert run_third()["message"] == "the outside call failed"
        assert run_slow()["message"] == "the network did not answer in time"
        assert run_session(studio, base, NOW)["message"] == "the session is not valid"
        recorded = []
        for fault in ("database", "third_party", "slow", "session"):
            recorded.append(call(base, "POST", "/api/chaos", {
                "release": "rel-1", "fault": fault, "now": NOW, "base": base,
            })[1])
        assert {row["fault"] for row in recorded[-1]["rows"]} == {"database", "third_party", "slow", "session"}
        assert all(row["result"]["recovered"] is True and "Traceback" not in row["result"]["message"] for row in recorded)
        assert recorded[0]["item"]
        assert any(row["text"] == "the database is unreachable" for row in studio.inbox.items())
        assert len(chaos_for(studio.unit.conn, "rel-1")) == 4
        faults = sorted(path.stem for path in (ROOT / "tests" / "chaos").glob("*.py"))
        assert faults == ["database", "session", "slow", "third_party"]
        spoken = call(base, "POST", "/api/harness/speak", {
            "sentence": "Andy, turn on a harness for inspector", "now": NOW,
        })[1]
        other = call(base, "POST", "/api/harness/speak", {
            "sentence": "Andy, turn on a harness for ops-support", "now": NOW,
        })[1]
        assert spoken["agent"] == "inspector" and spoken["piece"] == "check" and spoken["seen_red"] == 1
        assert other["agent"] == "ops-support" and other["piece"] == "instrument"
        assert any("Read back: harness for inspector" in row["body"] for row in studio.inbox.outs("andy"))
        worse = call(base, "POST", "/api/harness/worse", {"id": spoken["id"]})[1]
        assert worse["row"]["active"] == 0 and worse["line"].startswith("Harness off")
        assert "14 px text" in " ".join(grade("p { font-size: 14px; }"))
        assert "two actions" in grade("<article><button>Save</button><button>Open</button></article>")
        assert "button shorter than 56 px" in grade("button { height: 40px; }")
        assert "needs more than one tap" in grade('<button data-taps="2">Save</button>')
        long = "<p>" + " ".join(["word"] * 13) + "</p>"
        assert "sentence over 12 words" in grade(long)
        assert any(item.startswith("jargon ") for item in grade("<p>The screen says idempotency here.</p>"))
        from orchestrator.patch_canary import check_patch
        clean = tmp_path / "clean"
        (clean / "host").mkdir(parents=True)
        (clean / "host" / "readme.txt").write_text("studio widgets\n")
        assert check_patch(clean, ROOT / "patches" / "studio_ui.patch")["ok"] is True
        (clean / "host" / "readme.txt").write_text("changed\n")
        conflict = check_patch(clean, ROOT / "patches" / "studio_ui.patch")
        assert conflict["ok"] is False and conflict["detail"]
    finally:
        httpd.shutdown()
