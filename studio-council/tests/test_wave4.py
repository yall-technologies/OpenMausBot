"""Stage-1 loops, weekly upkeep, the cost view, the inspector sample, and context files."""

import hashlib
import os
import sqlite3
import subprocess
import sys
from datetime import datetime

from orchestrator.context_export import export_bytes
from orchestrator.context_import import import_bytes
from orchestrator.db.inbox_store import InboxError
from orchestrator.db.unit import rows
from orchestrator.routines import weekly_due
from orchestrator.stage_checks import inspector_sample
from orchestrator.studio import ROOT
from tests.test_inbox_live import NOW, boot, call

STAGE1 = (
    "studio-self-watch", "mac-heartbeat", "uptime-journey", "key-calendar",
    "vendor-limits", "backup-check", "weekly-dependency-scan",
    "capability-retest", "upstream-canary",
)


def test_stage1_loops_write_a_row_and_a_gap_is_red(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        listed = {row["id"]: row for row in studio.loop_rows}
        for loop_id in STAGE1:
            assert listed[loop_id]["stage"] == 1
        assert "canary" in listed["upstream-canary"]["check"]
        assert "capability" in listed["capability-retest"]["check"]
        assert "tracker-canary" in listed["tracker-canary"]["check"]
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        for args in (
            ["canary"],
            ["capability", "--file", str(ROOT / "control" / "capabilities.json")],
            ["tracker-canary", "--db", str(studio.db_path)],
        ):
            proc = subprocess.run(
                [sys.executable, "-m", "orchestrator.checks", *args],
                cwd=ROOT, env=env, capture_output=True, text=True,
            )
            assert proc.returncode in {0, 10}, proc.stderr
        first = call(base, "POST", "/api/tick", {"now": NOW})[1]
        assert {row["id"] for row in first["loops"]} == set(STAGE1)
        runs = call(base, "GET", "/api/loop-runs")[1]
        assert {row["loop_id"] for row in runs} >= set(STAGE1)
        assert all(row["seconds"] >= 0 and row["tokens"] == 0 for row in runs)
        assert call(base, "POST", "/api/tick", {"now": NOW})[1]["loops"] == []
        assert call(base, "GET", "/api/loops/report?now=2026-12-17T15:05:00")[1]["line"] == "RED"
        studio.loops.add_run("cost-1", "weekly-cost", NOW, 1.5, "fine", 0, "tokens 12", None, 12, 0)
        cost = {row["loop_id"]: row for row in call(base, "GET", "/api/loop-cost")[1]}
        assert cost["weekly-cost"]["tokens"] == 12 and cost["weekly-cost"]["seconds"] >= 1.5
    finally:
        httpd.shutdown()


def test_weekly_upkeep_loads_its_prompt_and_skips_the_same_week(tmp_path):
    _studio, httpd, base = boot(tmp_path)
    try:
        listed = call(base, "GET", "/api/routines")[1]
        assert len(listed) == 1
        routine = listed[0]
        assert routine["id"] == "weekly-upkeep" and routine["bot"] == "ops-support"
        assert routine["cron"] == "0 9 * * 1" and routine["enabled"] is True
        assert routine["prompt_bytes"] > 0
        monday = "2026-12-21T09:00:00"
        assert weekly_due(datetime.fromisoformat(monday))
        assert weekly_due(datetime.fromisoformat("2026-12-21T10:00:00")) is False
        first = call(base, "POST", "/api/routines/weekly", {"now": monday})[1]
        assert first["skipped"] is False and first["result"] == "fine"
        assert first["prompt_sha"] == routine["prompt_sha"]
        second = call(base, "POST", "/api/routines/weekly", {"now": "2026-12-21T09:30:00"})[1]
        assert second["skipped"] is True and second["id"] == first["id"]
        later = call(base, "POST", "/api/routines/weekly", {"now": "2026-12-28T09:00:00"})[1]
        assert later["skipped"] is False and later["id"] != first["id"]
        ticked = call(base, "POST", "/api/tick", {"now": monday})[1]
        assert ticked["weekly"]["skipped"] is True
    finally:
        httpd.shutdown()


def test_inspector_sample_files_a_wrong_judgement(tmp_path):
    studio, httpd, _base = boot(tmp_path)
    try:
        for index in range(9):
            studio.loops.add_run(f"s{index}", "studio-self-watch", NOW, 0.1, "fine", 0, "ok", None, 0, 0)
        studio.loops.add_run("bad", "studio-self-watch", NOW, 0.1, "fine", 7, "nope", None, 0, 0)
        assert inspector_sample(studio.db_path) == 10
        found = rows(studio.unit.conn, "SELECT * FROM root_causes WHERE failure_kind = 'loop'")
        assert len(found) == 1 and found[0]["failure_ref"] == "bad"
        assert inspector_sample(studio.db_path) == 10
        assert len(rows(studio.unit.conn, "SELECT * FROM root_causes WHERE failure_kind = 'loop'")) == 1
    finally:
        httpd.shutdown()


def test_run_side_tables_refuse_a_bad_row(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        names = {row["name"] for row in rows(studio.unit.conn, "SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert {"loop_runs", "key_registry", "incidents", "inbound_events"} <= names
        refused = False
        try:
            studio.loops.add_run("t1", "studio-self-watch", NOW, 1, "tripped", 10, "out", None)
        except InboxError:
            refused = True
        assert refused
        code, key = call(base, "POST", "/api/keys", {
            "id": "k1", "capability_id": "mail", "vendor": "post", "scope": "send",
            "access": "write", "used_by": "ops", "stored_in": "vault", "revoke_steps": "rotate",
            "last_review_at": NOW, "proves_as": "studio",
        })
        assert code == 201 and "secret" not in key
        stored = studio.loops.keys()[0]
        for column in ("capability_id", "vendor", "scope", "access", "used_by", "stored_in", "expires_at", "revoke_steps", "last_review_at", "proves_as", "proved_at"):
            assert column in stored
        studio.loops.add_incident("inc-1", "horse", NOW, "uptime-journey")
        closed = call(base, "POST", "/api/incidents/inc-1/close", {"closed_at": NOW})
        assert closed[0] == 409
        unsigned = call(base, "POST", "/api/inbound", {
            "id": "in-0", "source": "pay", "kind": "event", "received_at": NOW,
            "payload_path": "/tmp/p", "signature_ok": 0,
        })
        assert unsigned[0] == 400
        db_refused = False
        try:
            studio.unit.conn.execute("INSERT INTO inbound_events (id, signature_ok) VALUES ('raw', 0)")
        except sqlite3.IntegrityError:
            db_refused = True
        assert db_refused
        assert call(base, "POST", "/api/root-causes", {"id": "rc-inc", "failure_kind": "incident", "summary": "uptime"})[0] == 201
        assert call(base, "POST", "/api/root-causes", {"id": "rc-loop", "failure_kind": "loop", "summary": "sample"})[0] == 201
    finally:
        httpd.shutdown()


def test_context_export_and_import_keep_the_bytes(tmp_path):
    root = tmp_path / "context"
    (root / "ada").mkdir(parents=True)
    (root / "ada" / "blob.bin").write_bytes(b"\xff\xfe exact")
    blob = export_bytes(root)
    dest = tmp_path / "copy"
    import_bytes(dest, blob)
    assert (dest / "ada" / "blob.bin").read_bytes() == b"\xff\xfe exact"
    assert hashlib.sha256((dest / "ada" / "blob.bin").read_bytes()).hexdigest() == hashlib.sha256(b"\xff\xfe exact").hexdigest()
