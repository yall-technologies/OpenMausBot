"""Vision triage, axe reports, preview watches, and the design evidence pack."""

from datetime import datetime, timedelta

from orchestrator.design_rules import tap_problems
from orchestrator.personas import COUNCIL, PERSONAS
from orchestrator.vision_triage import checklist_lines, validate
from orchestrator.visual_run import hashes
from tests.test_inbox_live import NOW, boot, call

TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]


def test_vision_axe_and_manifest(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        clean = call(base, "POST", "/api/vision", {"shots": [{"name": "list.png", "contrast": 7}], "now": NOW})[1]
        assert clean["loaded"] is False
        assert clean["findings"][0]["severity"] == "OK"
        assert clean["prompts"] == ["checklist"]
        assert clean["fails"] is False
        broken = call(base, "POST", "/api/vision", {
            "shots": [{"name": "list.png", "overlap": True, "confirm": True}, {"name": "other.png", "contrast": 7}],
            "file": True, "now": NOW,
        })[1]
        assert broken["fails"] is True
        assert broken["prompts"].count("second") == 1
        assert "checklist" in broken["prompts"]
        withdrawn = call(base, "POST", "/api/vision", {
            "shots": [{"name": "list.png", "overlap": True, "confirm": False}], "now": NOW,
        })[1]
        assert withdrawn["fails"] is False and withdrawn["findings"][0]["severity"] == "OK"
        filed = call(base, "POST", "/api/vision", {
            "shots": [{"name": "a.png", "misaligned": True}, {"name": "b.png", "off_token": True}],
            "file": True, "now": NOW,
        })[1]
        assert len(filed["items"]) == 2
        texts = [row["text"] for row in studio.inbox.items()]
        assert any(text.startswith("Wrong") for text in texts) and any(text.startswith("Polish") for text in texts)
        bad_axe = call(base, "POST", "/api/axe", {"report": {"tags_run": TAGS, "violations": [{"id": "color-contrast"}]}})[1]
        assert bad_axe["ok"] is False and bad_axe["problems"] == ["color-contrast"]
        assert call(base, "POST", "/api/axe", {"report": {"tags_run": TAGS, "violations": []}})[1]["ok"] is True
        shots = {"list.png": "abc"}
        attached = call(base, "POST", "/api/visual-manifest", {
            "shots": shots, "axe": {"violations": []}, "findings": clean["findings"],
            "commit": "abc123", "pr": "pr-1", "now": NOW,
        })[1]
        assert attached["hash"] == attached["pr"] == attached["pack"]
        folder = tmp_path / "shots"
        folder.mkdir()
        (folder / "one.png").write_bytes(b"png")
        first, second, third = hashes(folder), hashes(folder), hashes(folder)
        assert first == second == third
        assert tap_problems([{"name": "save", "w": 20, "h": 20}]) == ["save"]
        assert len(checklist_lines()) == 6
        try:
            validate({"shot": "a", "severity": "Nope", "kind": "x", "note": "y"})
            refused = False
        except ValueError:
            refused = True
        assert refused
    finally:
        httpd.shutdown()


def test_preview_a11y_personas_and_sweep(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        caught = call(base, "POST", "/api/preview-journey", {"journeys": [
            {"name": "find", "steps": [{"ok": True}, {"ok": False}]},
            {"name": "buy", "steps": [{"ok": True}]},
        ]})[1]
        assert caught == {"caught": ["find"], "inspector_called": False}
        down = datetime.fromisoformat(NOW) - timedelta(minutes=4)
        opened = call(base, "POST", "/api/outage", {"down": down.isoformat(timespec="seconds"), "now": NOW})[1]["incident"]
        assert opened
        late = datetime.fromisoformat(NOW) - timedelta(minutes=6)
        assert call(base, "POST", "/api/outage", {"down": late.isoformat(timespec="seconds"), "now": NOW})[1]["incident"] is None
        folder = tmp_path / "a11y"
        folder.mkdir()
        for name in ("keyboard", "focus", "reader", "zoom", "colour"):
            (folder / f"{name}.png").write_bytes(b"png")
        assert call(base, "POST", "/api/a11y", {"item": "item-1", "folder": str(folder)})[0] == 400
        (folder / "errors.png").write_bytes(b"png")
        ready = call(base, "POST", "/api/a11y", {"item": "item-1", "folder": str(folder)})[1]
        assert ready["verified"] is True and len(ready["checks"]) == 6
        reports = call(base, "POST", "/api/personas", {"journeys": [
            {"name": "find", "steps": [{"id": "dead", "dead_end": True}]},
            {"name": "buy", "steps": [{"id": "pay", "pointer_only": True}]},
        ]})[1]["reports"]
        assert any(row["journey"] == "find" and row["step"] == "dead" for row in reports)
        assert any(row["persona"] == "keyboard" and row["step"] == "pay" for row in reports)
        assert {row["family"] for row in PERSONAS}.isdisjoint(COUNCIL)
        assert {row["name"] for row in PERSONAS} == {"careless", "hurried", "small-screen", "keyboard"}
        app = tmp_path / "app"
        app.mkdir()
        (app / "page.txt").write_text("unchanged\n")
        from orchestrator.audit_sweep import tree_hash
        before = tree_hash(app)
        findings = [
            {"shot": "list", "severity": "Polish", "screenshot": "list.png"},
            {"shot": "pay", "severity": "Broken", "screenshot": "pay.png"},
            {"shot": "form", "severity": "Wrong", "screenshot": "form.png"},
        ]
        ids = call(base, "POST", "/api/audit-sweep", {"findings": findings, "now": NOW})[1]["items"]
        assert len(ids) == 3 and tree_hash(app) == before
        texts = [row["text"] for row in studio.inbox.items() if row["id"] in ids]
        assert texts[0].startswith("Broken") and texts[1].startswith("Wrong") and texts[2].startswith("Polish")
        brief = call(base, "POST", "/api/design-brief", {
            "screens": [
                {"shot": "list.png", "note": "the list is empty", "uses": 4},
                {"shot": "pay.png", "note": "the pay button overlaps", "uses": 9},
            ],
            "catalog": ["button.tsx", "card.tsx"],
            "findings": findings + [{"shot": "menu", "severity": "OK", "screenshot": "menu.png"}],
        })[1]
        assert [row["words"] for row in brief["screenshots"]] == ["the list is empty", "the pay button overlaps"]
        assert [row["uses"] for row in brief["screenshots"]] == [4, 9]
        assert brief["catalog"] == ["button.tsx", "card.tsx"]
        assert len(brief["worst"]) == 3 and brief["worst"][0]["severity"] == "Broken"
    finally:
        httpd.shutdown()
