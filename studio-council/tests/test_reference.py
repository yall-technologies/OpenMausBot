"""The brief only reuses reference paths that exist on disk."""

from tests.test_inbox_live import NOW, boot, call


def test_missing_reference_paths_are_recorded(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        root = tmp_path / "horse"
        (root / "web/app/(app)/barn").mkdir(parents=True)
        (root / "web/lib/barn").mkdir(parents=True)
        brief = call(base, "POST", "/api/brief", {"goal": "a barn list", "root": str(root), "now": NOW})[1]
        assert brief["reuse"] == ["web/app/(app)/barn/", "web/lib/barn/"]
        assert brief["missing"] == ["web/components/barn/"]
    finally:
        httpd.shutdown()
    del studio
