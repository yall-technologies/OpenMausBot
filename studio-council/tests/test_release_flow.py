"""Error budget from stored probes, a real release probe, and a restore log on disk."""

import os
import subprocess
import sys

from orchestrator.db.release_store import releases
from orchestrator.error_budget import allow_merge, record_probes
from orchestrator.readiness import record
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call


def test_spent_budget_refuses_a_feature_and_logs_an_override(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        codes = [10, 10] + [0] * 98
        assert call(base, "POST", "/api/budget", {"codes": codes, "kind": "feature", "now": NOW})[1]["allowed"] is False
        assert call(base, "POST", "/api/budget", {"codes": [], "kind": "fix", "now": NOW})[1]["allowed"] is True
        allowed = call(base, "POST", "/api/budget", {
            "codes": [], "kind": "feature", "override": "ship the list anyway", "now": NOW,
        })[1]["allowed"]
        assert allowed is True
        from orchestrator.db.release_store import overrides
        assert overrides(studio.unit.conn)[0]["owner_words"] == "ship the list anyway"
        record_probes(studio.unit.conn, [0] * 100, NOW)
        assert allow_merge(studio.unit.conn, "feature", None, NOW) is True
    finally:
        httpd.shutdown()


def test_bad_probe_rolls_the_release_back(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        ok = f"{sys.executable} -c \"raise SystemExit(0)\""
        bad = f"{sys.executable} -c \"raise SystemExit(10)\""
        health = base + "/health"
        failed = call(base, "POST", "/api/release", {
            "commands": {"family": bad, "small": ok, "everyone": ok},
            "health": health, "now": NOW,
        })[1]
        assert failed["final"] == "rolled_back" and failed["reached"] == ["family"]
        assert failed["probe_exit"] == 10
        row = releases(studio.unit.conn)[-1]
        assert row["stage"] == "rolled_back" and row["commit_sha"] == failed["commit_sha"]
        assert "health" in row["metrics"]
        later = call(base, "POST", "/api/release", {
            "commands": {"family": ok, "small": bad, "everyone": ok},
            "health": health, "now": NOW,
        })[1]
        assert later["final"] == "rolled_back" and later["reached"] == ["family", "small"]
        assert later["probe_exit"] == 10 and "everyone" not in later["reached"]
        good = call(base, "POST", "/api/release", {
            "commands": {"family": ok, "small": ok, "everyone": ok},
            "health": health, "now": NOW,
        })[1]
        assert good["final"] == "everyone" and good["probe_exit"] == 0
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        cli = subprocess.run(
            [sys.executable, "-m", "orchestrator.cli", "--db", str(studio.db_path), "--horse", str(studio.horse),
             "--worktrees", str(studio.worktrees), "--context", str(studio.context_root),
             "release", "--health", health, "--family", ok, "--small", ok, "--everyone", ok, "--at", NOW],
            cwd=ROOT, env=env, capture_output=True, text=True,
        )
        assert cli.returncode == 0 and "everyone" in cli.stdout
    finally:
        httpd.shutdown()


def test_backup_log_on_disk_names_the_failed_line(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        log = tmp_path / "restore.log"
        log.write_text("restore ok\nrestore failed: page 4 checksum\n")
        failed = call(base, "POST", "/api/readiness", {"log": str(log), "now": NOW})[1]["failed"]
        assert failed == ["restore failed: page 4 checksum"]
        assert record(studio.unit.conn, log, NOW) == ["restore failed: page 4 checksum"]
    finally:
        httpd.shutdown()
