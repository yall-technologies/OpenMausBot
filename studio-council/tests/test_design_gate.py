"""Design gate: hex outside tokens, a raw button, a missing state, a catalog miss."""

from pathlib import Path

from orchestrator.db.release_store import findings
from orchestrator.design_gate import problems, record
from tests.test_inbox_live import NOW, boot

EIGHT = "loading empty error no permission offline success first use too much content"


def test_design_gate_rejects_the_planted_faults(tmp_path: Path):
    (tmp_path / "tokens.css").write_text("color: #112233;")
    (tmp_path / "feature.css").write_text("color: #abcdef;")
    (tmp_path / "ui").mkdir()
    (tmp_path / "ui" / "button.html").write_text("<button type='button'>Save</button>")
    (tmp_path / "page.html").write_text("<button type='button'>Save</button>")
    screen = tmp_path / "screens"
    screen.mkdir()
    (screen / "list.html").write_text(EIGHT.replace("offline", ""))
    (tmp_path / "catalog.txt").write_text("card\n")
    components = tmp_path / "components"
    components.mkdir()
    (components / "card.tsx").write_text("export const card = true\n")
    (components / "orphan.tsx").write_text("export const orphan = true\n")
    found = " ".join(problems(tmp_path))
    assert "feature.css: hex outside tokens" in found
    assert "tokens.css" not in found
    assert "page.html: raw button" in found
    assert "ui/button.html" not in found
    assert "missing offline" in found
    assert "orphan.tsx: no catalog entry" in found
    assert "card.tsx" not in found
    studio, httpd, _base = boot(tmp_path / "run")
    try:
        stored = record(studio.unit.conn, tmp_path, NOW)
        assert stored == problems(tmp_path)
        assert findings(studio.unit.conn)
    finally:
        httpd.shutdown()
