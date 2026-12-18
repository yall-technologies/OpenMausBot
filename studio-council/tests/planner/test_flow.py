from datetime import datetime, timezone

from orchestrator.db.reuse_io import reuse_rows
from orchestrator.planner.replan import on_finish
from orchestrator.planner.reuse_first import ReuseError, reuse_first
from orchestrator.step_auditor import AuditError, audit
from tests.live_http import Running


def test_notifications_reuse_overrun_and_auditor():
    with Running() as api:
        conn = api.httpd.app["conn"]
        conn.execute("CREATE TABLE notifications (id TEXT)")
        task = {"id": "t-note", "milestone": "m-note", "title": "send notifications"}
        try:
            reuse_first(conn, task)
            refused = False
        except ReuseError as exc:
            refused = "answered" in str(exc)
        attached = reuse_first(conn, {**task, "answer": "reuse notifications"})
        quiet = on_finish(conn, "barn", "t-note", 10, 20)
        stamp = datetime(2026, 12, 18, 15, 4, tzinfo=timezone.utc)
        late = on_finish(conn, "barn", "t-note", 90, 20, now=stamp)
        stored = conn.execute(
            "SELECT made_at FROM forecasts WHERE id = ?", (late["forecast_id"],)
        ).fetchone()[0]
        try:
            audit("m-empty", [], [])
            missing = ""
        except AuditError as exc:
            missing = str(exc)
        try:
            audit("m-note", reuse_rows(conn, "m-note"), [{"name": "stock", "passed": True, "code_exists": False}])
            sent = ""
        except AuditError as exc:
            sent = str(exc)
        ok = audit("m-note", reuse_rows(conn, "m-note"), [{"name": "stock", "passed": True, "code_exists": True}])
    assert refused
    assert attached["table"] == "notifications"
    assert quiet["reforecast"] is False
    assert late["reforecast"] is True
    assert stored == "2026-12-18T15:04:00Z"
    assert missing == "m-empty"
    assert sent.startswith("sent back")
    assert ok["ok"] is True
