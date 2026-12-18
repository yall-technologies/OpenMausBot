"""Mission Control panels, owner notes, tokens, and the company colours."""

from pathlib import Path

from orchestrator.company_view import colour
from orchestrator.db.unit import open_readonly
from orchestrator.first_grade import grade
from orchestrator.mission_control import render_offline
from orchestrator.server import make_server
from orchestrator.tokens import matches, render, write
from tests.test_inbox_live import NOW, boot, call, register


def test_mission_control_page_and_pause(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        health = call(base, "GET", "/health")
        assert health[0] == 200 and health[1]["ok"] is True
        try:
            make_server(studio, "0.0.0.0", 0)
            refused = False
        except ValueError:
            refused = True
        assert refused
        assert call(base, "POST", "/api/pause", {})[0] == 409
        assert call(base, "POST", "/api/pause", {"confirm": True})[1]["paused"] == "1"
        register(base, "haybarn", "alpha hay barn supplies")
        assert call(base, "POST", "/api/gate-runs", {
            "workspace": "haybarn", "command": "quality", "exit_code": 0, "output_path": "out.txt", "now": NOW,
        })[0] == 201
        page = call(base, "GET", "/mission")
        assert page[0] == 200 and b"quality" in page[1]
        assert call(base, "POST", "/api/audits", {"scope": "local", "now": NOW})[0] == 201
        readonly = open_readonly(studio.db_path)
        try:
            readonly.execute("INSERT INTO mission_audits (id, scope, at) VALUES ('nope', 'x', 'y')")
            raised = False
        except Exception:
            raised = True
        finally:
            readonly.close()
        assert raised
        offline = render_offline(studio.db_path).decode()
        assert "Mission Control" in offline
        httpd.shutdown()
        httpd = None
        assert studio.tick(__import__("datetime").datetime.fromisoformat(NOW))["loops"] is not None
    finally:
        if httpd is not None:
            httpd.shutdown()


def test_panels_notes_tokens_and_grade(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        steps = [{"item": "item-1", "step": index, "state": "done" if index < 11 else "running"} for index in range(1, 12)]
        call(base, "POST", "/api/mission/facts", {
            "now": NOW,
            "brakes": {"attempt": 2, "plan": "B", "escalations": 1, "minutes_left": 12},
            "positions": [
                {"decision": "d1", "model": "deepseek-v4.1-flash:1214", "position": "ship", "signed": 1},
                {"decision": "d1", "model": "kimi-k3.1-pro", "position": "hold", "signed": 0},
            ],
            "machine": [
                {"model": "deepseek-v4.1-flash:1214", "up": 1, "memory_mb": 512, "queue": 0},
                {"model": "kimi-k3.1-pro", "up": 0, "memory_mb": 0, "queue": 2},
            ],
            "routes": [{"item": "item-1", "pick": "haybarn"}],
            "steps": steps,
            "shots": [{"size": "390x844", "finding": "clear"}, {"size": "1440x900", "finding": "overlap"}],
            "report": {"day": "2026-12-17", "lines": "loops clear\nkeys clear"},
            "trials": ["split the page"],
        })
        page = call(base, "GET", "/mission?item=item-1")[1].decode()
        for needle in (
            "attempt 2", "plan B", "escalations 1", "minutes 12",
            "deepseek-v4.1-flash:1214 ship signed", "kimi-k3.1-pro hold unsigned",
            "390x844 clear", "1440x900 overlap",
            "done 0", "loops clear", "split the page", "item-1 haybarn",
            "memory 512", "down memory 0", "step 11 running", "Report filed",
        ):
            assert needle in page, needle
        assert any(row["signal"] in {"clear", "broken", "tripped", "missed", "incident", "past due", "probation"} for row in call(base, "GET", "/api/mission")[1]["company"])
        assert colour("broken", False, False, False) == {"colour": "red", "signal": "broken"}
        assert colour("tripped", False, False, False)["colour"] == "amber"
        assert colour(None, False, False, False) == {"colour": "green", "signal": "clear"}
        assert call(base, "POST", "/api/owner-notes", {"kind": "gossip", "body": "no", "now": NOW})[0] == 400
        assert call(base, "POST", "/api/owner-notes", {"kind": "shipped", "body": "live link", "now": NOW})[0] == 201
        assert call(base, "POST", "/api/mission/push", {"item": "item-1", "now": NOW})[1]["sent"] is True
        assert call(base, "POST", "/api/mission/push", {"item": "item-1", "now": "2026-12-17T15:00:00"})[1]["sent"] is False
        assert call(base, "POST", "/api/mission/push", {"item": "item-1", "now": "2026-12-17T15:00:02"})[1]["sent"] is True
        for _ in range(4):
            assert call(base, "POST", "/api/status-asks", {"panel": "gates", "now": NOW})[1]["item"] is None
        opened = call(base, "POST", "/api/status-asks", {"panel": "gates", "now": NOW})[1]
        assert opened["count"] == 5 and opened["item"]
        row = call(base, "POST", "/api/catalog-rows", {
            "name": "gates", "owner": "design", "test": "test_wave9", "verified": "2026-11-01T00:00:00",
            "undo": "remove the panel", "now": NOW,
        })[1]
        assert row["rows"][0]["added_by_studio"] == 1 and "gates" in row["stale"]
        stopped = call(base, "POST", "/api/page-watch", {"up": False, "now": NOW})[1]["item"]
        assert stopped and any(item["id"] == stopped for item in studio.inbox.items())
        css = render({"accent": "#112233"})
        assert matches(css, {"accent": "#112233"})
        assert not matches(css, {"accent": "#000000"})
        written = write(tmp_path / "tokens.css")
        assert "--accent: #9a3412;" in written
        assert 'href="/tokens.css"' in Path("ui/index.html").read_text()
        assert 'href="/tokens.css"' in Path("ui/inbox.html").read_text()
        assert grade("p { font-size: 14px; }") == ["14 px text"]
        assert "two actions" in grade("<article><button type='button'>A</button><button type='button'>B</button></article>")
        assert "config key" in grade("<p>MAIL_KEY</p>")
        assert grade(Path("ui/index.html").read_text()) == []
        plist = Path("launchd/com.studio.missioncontrol.plist").read_text()
        assert "8811" in plist and "com.studio.missioncontrol" in plist
        turned = call(base, "POST", "/api/harness", {"agent": "inspector", "now": NOW})[1]
        assert turned["seen_red"] == 1 and turned["passed"] == 1 and turned["report"].startswith("On.")
        off = call(base, "POST", "/api/harness", {"off": True, "id": turned["id"]})[1]
        assert off["active"] == 0
    finally:
        httpd.shutdown()
