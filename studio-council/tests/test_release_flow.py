"""Error budget, staged release, and a backup line that did not restore."""

from orchestrator.error_budget import allow_merge, budget_spent
from orchestrator.readiness import record
from orchestrator.staged_release import run_release
from orchestrator.db.release_store import overrides, releases
from tests.test_inbox_live import NOW, boot


def _probes(bad: int) -> list[bool]:
    return [True] * bad + [False] * (100 - bad)


def test_spent_budget_refuses_a_feature_and_logs_an_override(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        assert budget_spent(_probes(2)) is True
        assert budget_spent(_probes(1)) is False
        assert allow_merge(studio.unit.conn, True, "feature", None, NOW) is False
        assert allow_merge(studio.unit.conn, True, "fix", None, NOW) is True
        assert allow_merge(studio.unit.conn, True, "feature", "ship the list anyway", NOW) is True
        logged = overrides(studio.unit.conn)
        assert logged and logged[0]["owner_words"] == "ship the list anyway"
    finally:
        httpd.shutdown()
    del base


def test_bad_release_stops_at_the_family_and_a_good_one_reaches_everyone(tmp_path):
    studio, httpd, _base = boot(tmp_path)
    try:
        bad = run_release(studio.unit.conn, "family", NOW)
        assert bad["final"] == "rolled_back" and bad["reached"] == ["family"]
        assert releases(studio.unit.conn)[-1]["stage"] == "rolled_back"
        good = run_release(studio.unit.conn, None, NOW)
        assert good["final"] == "everyone" and good["reached"] == ["family", "small", "everyone"]
    finally:
        httpd.shutdown()


def test_backup_that_does_not_restore_names_the_line(tmp_path):
    studio, httpd, _base = boot(tmp_path)
    try:
        log = "restore ok\nrestore failed: page 4 checksum\n"
        failed = record(studio.unit.conn, log, NOW)
        assert failed == ["restore failed: page 4 checksum"]
    finally:
        httpd.shutdown()
