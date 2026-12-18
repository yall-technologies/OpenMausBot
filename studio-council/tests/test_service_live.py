"""Schedules, loops, context, and the workspace guard over the live server."""

import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from orchestrator.studio import ROOT
from orchestrator.workspace import commit_milestone, remove_done, resolve
from tests.test_inbox_live import NOW, boot, call, register


def test_schedules_fire_once_and_a_miss_is_reported(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        register(base, "haybarn", "alpha hay barn supplies")
        code, missed = call(base, "POST", "/api/schedules", {"what": "cannot fire this reminder", "who": "andy", "now": NOW})
        assert code == 201 and missed["state"] == "reported"
        still = call(base, "GET", "/api/schedules")[1]
        assert any(row["id"] == missed["id"] and row["state"] == "reported" for row in still)
        assert any("no fire time" in row["body"] for row in call(base, "GET", "/api/out?to=andy")[1])
        code, friday = call(base, "POST", "/api/schedules", {"what": "remind me Friday at 9", "who": "andy", "now": NOW})
        assert code == 201
        call(base, "POST", "/api/tick", {"now": NOW})
        assert call(base, "GET", "/api/out?to=owner")[1] == [] or all(row["kind"] != "reminder" for row in call(base, "GET", "/api/out?to=owner")[1])
        call(base, "POST", "/api/tick", {"now": "2026-12-18T09:00:00"})
        call(base, "POST", "/api/tick", {"now": "2026-12-18T09:00:00"})
        reminders = [row for row in call(base, "GET", "/api/out?to=owner")[1] if row["kind"] == "reminder"]
        assert len(reminders) == 1 and "\n" not in reminders[0]["body"]
        call(base, "POST", "/api/schedules", {"what": "check signups every monday", "who": "council", "now": NOW})
        call(base, "POST", "/api/tick", {"now": "2026-12-21T09:00:00"})
        call(base, "POST", "/api/tick", {"now": "2026-12-28T09:00:00"})
        call(base, "POST", "/api/tick", {"now": "2026-12-28T09:00:00"})
        assert len([row for row in call(base, "GET", "/api/out?to=council")[1] if row["kind"] == "brief"]) == 2
        call(base, "POST", "/api/schedules", {"what": "due on 2026-12-20", "workspace": "haybarn", "who": "andy", "now": NOW})
        call(base, "POST", "/api/tick", {"now": "2026-12-20T00:00:00"})
        status = call(base, "GET", "/api/status")[1]
        hay = next(row for row in status if row["workspace"] == "haybarn")
        assert hay["forecast_date"].startswith("2026-12-20")
        assert "due on 2026-12-20" in (hay["schedules"] or "")
    finally:
        httpd.shutdown()


def test_loops_trip_once_and_a_crash_is_broken(tmp_path):
    rows = json.loads((ROOT / "control" / "loops.json").read_text())
    for row in rows:
        if row["id"] == "uptime-journey":
            row["every"] = "1s"
            row["check"] = 'python3 -c "print(4); raise SystemExit(10)"'
        if row["id"] == "mac-heartbeat":
            row["every"] = "1s"
            row["check"] = 'python3 -c "raise SystemExit(2)"'
    path = tmp_path / "loops.json"
    path.write_text(json.dumps(rows))
    studio, httpd, base = boot(tmp_path / "run", path)
    try:
        proxy = tmp_path / "proxy.log"
        proxy.write_text("quiet\n")
        first = "2026-12-18T10:00:00"
        code, tick = call(base, "POST", "/api/tick", {"now": first})
        assert code == 200, tick
        by_id = {row["id"]: row for row in tick["loops"]}
        stage1 = {row["id"] for row in rows if row["stage"] == 1}
        assert stage1 <= set(by_id)
        assert "mail-health" not in by_id
        assert by_id["mac-heartbeat"]["result"] == "broken"
        assert by_id["uptime-journey"]["result"] == "tripped"
        assert proxy.read_text() == "quiet\n"
        second = call(base, "POST", "/api/tick", {"now": "2026-12-18T10:00:02"})[1]
        second_ids = {row["id"] for row in second["loops"]}
        assert "uptime-journey" in second_ids and "studio-self-watch" not in second_ids
        tripped = [row for row in call(base, "GET", "/api/inbox")[1] if row["loop_id"] == "uptime-journey"]
        assert len(tripped) == 1 and tripped[0]["trip_count"] == 2 and "4" in tripped[0]["text"]
        runs = call(base, "GET", "/api/loop-runs")[1]
        assert all(row["tokens"] == 0 for row in runs)
        assert call(base, "GET", "/api/loops/report?now=2026-12-18T10:02:02")[1]["line"] == "RED"
        incident = call(base, "GET", "/api/incidents")[1][0]
        assert call(base, "POST", f"/api/incidents/{incident['id']}/close", {"closed_at": first})[0] == 409
        call(base, "POST", "/api/root-causes", {"id": "cause-1", "failure_kind": "loop", "summary": "probe exited 10"})
        assert call(base, "POST", f"/api/incidents/{incident['id']}/close", {
            "closed_at": first, "root_cause_id": "cause-1", "new_check_id": "check-1", "status_note": "added the probe",
        })[0] == 200
        assert call(base, "POST", "/api/loops/propose", {"loop_id": "weekly-dependency-scan"})[1]["result"] == "rejected"
        assert call(base, "POST", "/api/loops/propose", {"loop_id": "studio-self-watch"})[1]["result"] == "accepted"
        assert call(base, "POST", "/api/loops/propose", {"loop_id": "mail-health"})[1]["result"] == "rejected"
        assert call(base, "POST", "/api/loops/propose", {"loop_id": "missing"})[1]["result"] == "rejected"
        for index in range(3):
            assert call(base, "POST", "/api/loops/hand", {"loop_id": "weekly-dependency-scan", "now": f"2026-12-18T11:00:0{index}"})[0] == 200
        assert call(base, "POST", "/api/loops/propose", {"loop_id": "weekly-dependency-scan"})[1]["result"] == "accepted"
        order = call(base, "GET", "/api/loops?usage=short")[1]["order"]
        assert order.index("key-calendar") < order.index("weekly-dependency-scan")
        assert call(base, "POST", "/api/loops/watch", {"loop_id": "uptime-journey", "now": first, "items": [{"id": "a"}, {"id": "b"}]})[1]["handled"] == ["a", "b"]
        assert call(base, "POST", "/api/loops/watch", {"loop_id": "uptime-journey", "now": first, "items": [{"id": "a"}, {"id": "b"}, {"id": "c"}]})[1]["handled"] == ["c"]
        assert call(base, "POST", "/api/inbound", {"id": "in-1", "source": "pay", "kind": "event", "received_at": first, "payload_path": "/tmp/p", "signature_ok": 0})[0] == 400
        assert call(base, "POST", "/api/inbound", {"id": "in-1", "source": "pay", "kind": "event", "received_at": first, "payload_path": "/tmp/p", "signature_ok": 1})[0] == 201
        assert call(base, "POST", "/api/keys", {"id": "k1", "capability_id": "mail", "vendor": "post", "scope": "send", "access": "write", "used_by": "ops", "stored_in": "vault", "revoke_steps": "rotate", "last_review_at": first, "secret": "nope"})[0] == 400
        code, key = call(base, "POST", "/api/keys", {"id": "k1", "capability_id": "mail", "vendor": "post", "scope": "send", "access": "write", "used_by": "ops", "stored_in": "vault", "revoke_steps": "rotate", "last_review_at": first, "proves_as": "studio"})
        assert code == 201 and "secret" not in key
        assert call(base, "POST", "/api/root-causes", {"id": "bad-kind", "failure_kind": "nope", "summary": "x"})[0] == 400
    finally:
        httpd.shutdown()


def test_context_readback_idle_guard_and_pause(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        register(base, "haybarn", "alpha hay barn supplies")
        call(base, "POST", "/api/messages", {
            "message_id": "pending", "thread_id": "growth", "author": "owner", "source": "thread",
            "body": "alpha hay barn supplies", "now": NOW,
        })
        owners = len(call(base, "GET", "/api/out?to=owner")[1])
        assert call(base, "POST", "/api/idle", {"now": "2026-12-17T18:00:00"})[1]["planned"] is True
        assert len(call(base, "GET", "/api/out?to=owner")[1]) == owners
        planning = [row for row in call(base, "GET", "/api/out?to=andy")[1] if row["kind"] == "planning"]
        assert len(planning) == 1 and "?" not in planning[0]["body"]
        call(base, "POST", "/api/events", {"kind": "type", "now": "2026-12-17T17:30:00", "workspace": "haybarn"})
        assert call(base, "POST", "/api/idle", {"now": "2026-12-17T18:00:00"})[1]["planned"] is False
        call(base, "POST", "/api/context/decisions", {"user": "ada", "decision": {"title": "ship the gate", "choice": "yes"}})
        secret_dir = studio.context_root / "bea" / "projects" / "other"
        secret_dir.mkdir(parents=True)
        (secret_dir / "note.txt").write_text("USERBSECRET")
        brief = call(base, "GET", "/api/context/brief?user=ada&project=barn")[1]["brief"]
        assert "ship the gate" in brief and "USERBSECRET" not in brief
        (studio.context_root / "ada" / "blob.bin").write_bytes(b"\xff\xfe exact")
        dest = tmp_path / "copy"
        subprocess.check_call([
            sys.executable, "-m", "orchestrator.cli",
            "--db", str(studio.db_path), "--horse", str(studio.horse),
            "--worktrees", str(studio.worktrees), "--context", str(studio.context_root),
            "context-copy", "--dest", str(dest),
        ], cwd=ROOT)
        assert (dest / "ada" / "blob.bin").read_bytes() == b"\xff\xfe exact"
        page = call(base, "POST", "/api/readback", {"idea": "a barn list", "journeys": ["find-hay"]})[1]
        assert page["question"] and "<form" in page["html"] and "<button" in page["html"]
        saved = call(base, "POST", "/api/readback/reaction", {"journey": "find-hay", "answer": "the owner finds hay"})[1]["test"]
        assert "the owner finds hay" in saved
        assert call(base, "POST", "/api/readback", {"idea": "a barn list for example", "journeys": ["find-hay"]})[1]["question"] is None
        projects = tmp_path / "projects"
        (projects / "rogue").mkdir(parents=True)
        (projects / "node_modules" / "pkg").mkdir(parents=True)
        (projects / "horse").mkdir()
        extra = tmp_path / "extra-tree"
        subprocess.check_call(["git", "-C", str(studio.horse), "worktree", "add", str(extra), "-b", "app/extra", "origin/main"], stdout=subprocess.DEVNULL)
        report = call(base, "POST", "/api/guard", {"projects": str(projects), "known": str(ROOT / "control" / "known_folders.txt"), "now": NOW})[1]
        assert "rogue" in report["unknown_dirs"] and "node_modules" not in report["unknown_dirs"]
        assert str(extra) in report["unknown_trees"] and extra.exists() and (projects / "rogue").exists()
        assert report["deleted"] == []
        assert any("unregistered worktree" in row["reason"] for row in studio.control.escalations())
        assert call(base, "POST", "/api/pause", {"confirm": True})[1]["paused"] == "1"
        assert call(base, "GET", "/health")[1]["paused"] == "1"
        call(base, "POST", "/api/gate-runs", {"workspace": "haybarn", "command": "pytest gates", "exit_code": 0, "output_path": "/tmp/out", "now": NOW})
        assert b"pytest gates" in call(base, "GET", "/")[1]
        assert call(base, "POST", "/api/workspaces", {
            "slug": "haybarn", "title": "alpha hay barn supplies", "summary": "alpha hay barn supplies", "now": NOW, "with_worktree": True,
        })[0] == 409
        tree = studio.worktrees / "haybarn"
        assert commit_milestone(tree, "one") == "app/haybarn"
        assert commit_milestone(tree, "two") == "app/haybarn"
        (tree / "dirty").write_text("wip")
        dirty = remove_done(studio.control, studio.horse, tree, "app/haybarn", datetime.fromisoformat(NOW))
        assert dirty["removed"] is False and tree.exists()
        (tree / "dirty").unlink()
        subprocess.check_call(["git", "-C", str(tree), "checkout", "--", "."], stdout=subprocess.DEVNULL)
        # status may still be clean after untracked file removal
        subprocess.check_call(["git", "-C", str(tree), "status", "--porcelain"])
        gone = remove_done(studio.control, studio.horse, tree, "app/haybarn", datetime.fromisoformat(NOW))
        assert gone["removed"] is True and not tree.exists()
        assert studio.control.branch("app/haybarn")["keep_until"].startswith("2027-01-16")
        assert resolve(studio.control, "haybarn")["slug"] == "haybarn"
        assert resolve(studio.control, "nope", similar=lambda _text, _rows: (0.80, None)) is None
        assert resolve(studio.control, "close", similar=lambda _text, rows: (0.86, rows[0]))["slug"] == "haybarn"
    finally:
        httpd.shutdown()
