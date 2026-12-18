"""A planted dummy loop and a planted demo page are refused."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from orchestrator.loop_runner import dummy_check, load_loops
from orchestrator.release_gate import release_ui
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call


def _with_check(command: str, tmp: Path) -> Path:
    rows = json.loads((ROOT / "control" / "loops.json").read_text())
    rows[0]["check"] = command
    path = tmp / "loops.json"
    path.write_text(json.dumps(rows))
    return path


@pytest.mark.parametrize("command", [
    "python3 -m orchestrator.checks ok",
    "true",
    ":",
    "echo ok",
])
def test_planted_dummy_loop_is_rejected(tmp_path, command):
    path = _with_check(command, tmp_path)
    with pytest.raises(ValueError, match="dummy"):
        load_loops(path)
    assert dummy_check(command)


def test_real_loops_and_ui_pass():
    rows = load_loops(ROOT / "control" / "loops.json")
    assert len(rows) == 24
    assert release_ui(ROOT / "ui") == []


def test_mail_health_trips_when_bounces_pass_the_limit(tmp_path):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    good = subprocess.run(
        [sys.executable, "-m", "orchestrator.checks", "mail-health", "--file", "control/mail_health.json"],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    assert good.returncode == 0 and "0" in good.stdout
    bad = tmp_path / "mail.json"
    bad.write_text(json.dumps({"bounces": 9, "inbox_ok": True, "max_bounces": 5}))
    tripped = subprocess.run(
        [sys.executable, "-m", "orchestrator.checks", "mail-health", "--file", str(bad)],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    assert tripped.returncode == 10 and "9" in tripped.stdout


def test_ledger_is_written_and_no_reply_is_sent(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        code, filed = call(base, "POST", "/api/messages", {
            "message_id": "m-ledger", "thread_id": "growth", "author": "owner", "source": "thread",
            "body": "order a haybale today", "now": NOW,
        })
        assert code == 200, filed
        ledger = call(base, "GET", "/api/ledger?message_id=m-ledger")[1]
        assert ledger and "haybale" in ledger[0]["quote"].lower()
        assert all(row["kind"] != "reply" for row in call(base, "GET", "/api/out")[1])
        page = call(base, "GET", "/mission")[1]
        assert b"Mission Control" in page and b"Pause all" in page
    finally:
        httpd.shutdown()


def test_planted_demo_ui_and_stub_are_rejected(tmp_path):
    page = tmp_path / "index.html"
    page.write_text("<main><p>lorem ipsum demo data</p></main>")
    assert any("demo placeholder" in item for item in release_ui(tmp_path))
    page.write_text("<script>echo ok</script>")
    assert any("unverified check stub" in item for item in release_ui(tmp_path))
    page.write_text("<main><h1>Mission Control</h1></main>")
    assert release_ui(tmp_path) == []


def test_chaos_files_inject_real_faults():
    folder = ROOT / "tests" / "chaos"
    markers = ("sqlite3", "urllib", "timeout", "HTTPServer", "ProgrammingError", "URLError")
    for path in sorted(folder.glob("*.py")):
        text = path.read_text()
        assert "return run_fault" not in text and "broken: bool" not in text
        assert any(marker in text for marker in markers)


def test_first_grade_rejects_long_sentences_and_jargon():
    from orchestrator.first_grade import grade
    long = "<p>" + " ".join(["word"] * 13) + "</p>"
    assert "sentence over 12 words" in grade(long)
    assert any(item == "jargon idempotency" for item in grade("<p>idempotency</p>"))
