"""Wave 11 part 2: release path, rehearsal, night run, asks, and sync."""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from orchestrator.db.migrate import apply_file, schema_dump, undo_file
from orchestrator.db.part2_store import asks, save_measure, save_ship, ship, times
from orchestrator.db.unit import open_db, ping_db
from orchestrator.distill_export import write_pairs
from orchestrator.first_grade import grade, jargon_words
from orchestrator.launch_review import CHECKS, run as review
from orchestrator.live_care import (
    FAMILY, OWNER_ONLY, abstain_rate, choose_way, close_done, file_asks, grade_night,
    correction_rates, intake_signal, next_question, park_old, record_session, repair, reply_gate, send_invites,
)
from orchestrator.loop_runner import report
from orchestrator.nightly import run_night
from orchestrator.patch_canary import check_patch
from orchestrator.rehearsal import drop_and_restore, recover_payment, roll_back_deploy
from orchestrator.release_path import (
    SHIPPED, arm_watch, budget_flag, deploy_message, inspector_pass, open_pull, refuse_agent_merge,
    qa_journey, review_verdicts, run_checks, run_job, shipped_note, stop_ship, workflow_order, write_pr_body,
)
from orchestrator.studio import ROOT
from orchestrator.supabase_sync import sync_once
from orchestrator.sync_batch import COPIED, compare_digests, report_lines, require_profile, seed_report, write_copied
from orchestrator.upstream_canary import run as canary
from orchestrator.widgets import show
from tests.test_inbox_live import NOW, boot, call


def test_ping_lives_in_the_db_package_and_glossary_loads():
    text = (ROOT / "orchestrator" / "chaos.py").read_text()
    assert ".execute(" not in text
    assert "idempotency" in jargon_words()
    assert any(item.startswith("jargon ") for item in grade("<p>idempotency</p>"))
    assert (ROOT / "patches" / "studio_ui.patch").is_file()
    assert show({"id": "item-1"}, "0") == []
    glossary = ROOT / "control" / "glossary.ts"
    assert glossary.is_file() and glossary.stat().st_size < 300 * 80
    lanes = json.loads((ROOT / "control" / "loops.json").read_text())
    backup = next(row for row in lanes if row["id"] == "backup-check")
    assert "orchestrator.checks backup" in backup["check"]


def test_release_job_stops_before_the_app_changes(tmp_path):
    app = tmp_path / "app.db"
    conn = open_db(app)
    conn.execute("CREATE TABLE kept (id INTEGER PRIMARY KEY)")
    from orchestrator.db.unit import checkpoint
    checkpoint(conn)
    conn.close()
    noop = tmp_path / "noop.sql"
    noop.write_text("-- noop\n")
    good = run_job(app, tmp_path / "good", noop)
    assert good["green"] is True and good["steps"] == ["backup", "migrate", "deploy"]
    assert good["three_way"] == "green"
    marker = tmp_path / "marker.sql"
    marker.write_text("CREATE TABLE marker (id INTEGER PRIMARY KEY);\n")
    changed = run_job(app, tmp_path / "changed", marker)
    assert changed["green"] is True and changed["three_way"] == "green"
    assert "marker" in schema_dump(open_db(app))
    assert "marker" not in schema_dump(open_db(tmp_path / "changed" / "backup.db"))
    before = app.read_bytes()
    bad = tmp_path / "bad.sql"
    bad.write_text("CREATE TABLE (\n")
    failed = run_job(app, tmp_path / "bad", bad)
    assert failed["green"] is False and failed["stopped_before"] == "deploy" and failed["app_unchanged"] is True
    assert app.read_bytes() == before
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text()
    assert workflow_order(workflow) == ["backup", "migrate", "deploy"]
    assert "backup --db" in workflow and "migrate --db" in workflow and "deploy --db" in workflow
    assert len(workflow.splitlines()) < 300
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    cli_app = tmp_path / "cli.db"
    cli_conn = open_db(cli_app)
    cli_conn.execute("CREATE TABLE kept (id INTEGER PRIMARY KEY)")
    from orchestrator.db.unit import checkpoint
    checkpoint(cli_conn)
    cli_conn.close()
    cli_work = tmp_path / "cli-work"
    base_cmd = [sys.executable, "-m", "orchestrator.release_path"]
    assert subprocess.run(base_cmd + ["backup", "--db", str(cli_app), "--work", str(cli_work)], cwd=ROOT, env=env).returncode == 0
    assert subprocess.run(base_cmd + ["migrate", "--db", str(cli_app), "--work", str(cli_work), "--file", str(noop)], cwd=ROOT, env=env).returncode == 0
    assert subprocess.run(base_cmd + ["deploy", "--db", str(cli_app), "--work", str(cli_work)], cwd=ROOT, env=env).returncode == 0
    assert subprocess.run(base_cmd + ["migrate", "--db", str(cli_app), "--work", str(cli_work), "--file", str(bad)], cwd=ROOT, env=env).returncode != 0


def test_pr_body_push_and_deploy_message(tmp_path):
    origin = tmp_path / "origin.git"
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "studio@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Studio"], check=True)
    (repo / "README").write_text("hi\n")
    subprocess.run(["git", "-C", str(repo), "add", "README"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "branch", "-M", "main"], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(origin)], check=True)
    subprocess.run(["git", "-C", str(repo), "push", "-u", "origin", "main"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-b", "app/haybarn"], check=True)
    body = tmp_path / "pr_body.md"
    write_pr_body(body, "hay list", "build it", "tests passed", "ada", "0056_part2.sql", "the table", "undo the migration")
    text = body.read_text()
    for needle in ("Item:", "Plan:", "Proof:", "Signed:", "Database changes:", "Cannot undo:", "How to undo:"):
        assert needle in text
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "gh.log"
    script = bindir / "gh"
    script.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$GH_LOG\"\n")
    script.chmod(0o755)
    old = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{bindir}:{old}"
    os.environ["GH_LOG"] = str(log)
    try:
        open_pull(repo, origin, "haybarn", "Hay list", body)
    finally:
        os.environ["PATH"] = old
    recorded = log.read_text()
    assert "pr" in recorded and "create" in recorded and "pr_body.md" in recorded
    heads = subprocess.run(["git", "--git-dir", str(origin), "branch"], check=True, capture_output=True, text=True)
    assert "app/haybarn" in heads.stdout
    message = deploy_message(["Bigger type", "Clearer prices", "One save"], "http://127.0.0.1/preview", "the journey passed", "the table", "none", "http://127.0.0.1/pr/1")
    assert message.count("\n") == 7 and message.endswith("Tap Merge to deploy")
    try:
        refuse_agent_merge("builder")
        raise AssertionError("an agent merge was allowed")
    except ValueError as exc:
        assert "denied" in str(exc)
    refuse_agent_merge("owner")
    flag = budget_flag(True, "feature")
    assert flag["flagged"] is True and flag["frozen"] is False and flag["allowed"] is False
    assert budget_flag(True, "fix")["allowed"] is True
    assert inspector_pass({"ci": "green", "tests": "green", "screenshots": "phone", "diff": "12"}) == "Verified"
    assert shipped_note("The list is live.").endswith(SHIPPED)
    watch = arm_watch(NOW)
    assert watch["until"] == "2026-12-17T15:30:00" and "three-way-match" in watch["watching"]
    stopped = stop_ship("http://127.0.0.1/rollback")
    assert stopped["stop"] is True and "rollback" in stopped["owner"]
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    checks = run_checks(repo, "http://127.0.0.1:8811/preview", "green")
    assert checks["web-ci"] == "green" and checks["three-way-match"] == "green" and checks["preview"].startswith("http")
    assert run_checks(repo, "http://127.0.0.1:8811/preview", "red")["three-way-match"] == "red"
    assert run_checks(tmp_path / "missing-repo", "http://127.0.0.1:8811/preview", "green")["web-ci"] == "red"
    journey = qa_journey(tmp_path / "shots", "pay", "<main>pay journey saved</main>")
    assert journey["status"] == ["Built", "Shown working"]
    png = Path(journey["shot"]).read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n") and b"IHDR" in png and b"IEND" in png
    assert json.loads(Path(journey["data"]).read_text())["saved"] is True
    failed_journey = qa_journey(tmp_path / "shots", "pay", "<main>error</main>")
    assert failed_journey["status"] == ["Built", "failed"]
    assert json.loads(Path(failed_journey["data"]).read_text())["saved"] is False
    verdicts = review_verdicts(["qa-release", "kimi-k3.1-pro"], {"ci": "green", "tests": "green", "screenshots": "phone", "diff": "4"})
    assert verdicts[-1]["verdict"] == "Verified" and set(verdicts[-1]["cited"]) <= {"ci", "tests", "screenshots", "diff"}
    refused = review_verdicts(["qa-release"], {"ci": "red", "tests": "red", "screenshots": "", "diff": "4"})
    assert refused[0]["verdict"] == "fail" and refused[-1]["verdict"] == "refused"


def test_readiness_rehearsal_and_reference(tmp_path):
    assert all(callable(check) for _name, check in CHECKS)
    live = tmp_path / "live.db"
    backup = tmp_path / "backup.db"
    conn = open_db(live)
    conn.execute("CREATE TABLE kept (id INTEGER PRIMARY KEY)")
    conn.close()
    from orchestrator.db.unit import copy_db
    copy_db(live, backup)
    studio, httpd, _base = boot(tmp_path)
    try:
        copy = tmp_path / "copy.db"
        drop_and_restore(studio.unit.conn, live, backup, copy)
        opened = open_db(copy)
        try:
            ping_db(opened)
            assert "kept" in schema_dump(opened)
        finally:
            opened.close()
        failed = review(studio.unit.conn, None, tmp_path / "missing.db")
        assert failed["failed"] == ["backup_restored"] and len(failed["lines"]) == 4
        ready = review(studio.unit.conn, backup, tmp_path / "restored-ready.db")
        assert ready["ok"] is True
        paid = recover_payment(studio.unit.conn, "hay")
        assert paid["state"] == "recovered" and paid["amount"] == 20
        previous = tmp_path / "previous.txt"
        previous.write_text("good\n")
        deployed = tmp_path / "deployed.txt"
        deployed.write_text("good\n")
        roll_back_deploy(studio.unit.conn, deployed, previous)
        assert deployed.read_text() == "good\n"
        recorded = {row["kind"] for row in times(studio.unit.conn)}
        assert recorded == {"database", "payment", "deploy"}
        assert all(row["seconds"] >= 0 for row in times(studio.unit.conn))
    finally:
        httpd.shutdown()
    rls = (ROOT / "db" / "cloud" / "0001_wheel_rls.sql").read_text()
    assert rls.count("ENABLE ROW LEVEL SECURITY") == 3 and len(rls.splitlines()) < 300
    mirror = ROOT / "db" / "cloud" / "0002_wheel_mirror.sql"
    fresh = open_db(tmp_path / "mirror.db")
    try:
        apply_file(fresh, mirror)
        first = schema_dump(fresh)
        undo_file(fresh, mirror)
        apply_file(fresh, mirror)
        assert schema_dump(fresh) == first and "playbooks" in first
    finally:
        fresh.close()
    cloud = (ROOT / ".github" / "workflows" / "cloud-db.yml").read_text()
    assert workflow_order(cloud) == ["apply", "undo", "apply"]
    assert "--action apply" in cloud and "--action undo" in cloud and len(cloud.splitlines()) < 300
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    cli_db = tmp_path / "cli-mirror.db"
    open_db(cli_db).close()
    migrate_cmd = [sys.executable, "-m", "orchestrator.db.migrate", "--db", str(cli_db), "--file", str(mirror)]
    assert subprocess.run(migrate_cmd + ["--action", "apply"], cwd=ROOT, env=env).returncode == 0
    assert subprocess.run(migrate_cmd + ["--action", "undo"], cwd=ROOT, env=env).returncode == 0
    assert subprocess.run(migrate_cmd + ["--action", "apply"], cwd=ROOT, env=env).returncode == 0
    checked = open_db(cli_db)
    try:
        assert "playbooks" in schema_dump(checked)
    finally:
        checked.close()
    outbox = (ROOT / "db" / "migrations" / "0058_outbox.sql").read_text()
    assert "outbox" in outbox and "0007_outbox.sql" not in str(list((ROOT / "db" / "migrations").glob("0007*")))
    assert len(outbox.splitlines()) < 300
    reference = json.loads((ROOT / "control" / "reference_app.json").read_text())
    assert reference["paths"] and len(json.dumps(reference).splitlines()) < 300


def test_night_invites_loop_and_abstain(tmp_path):
    db = tmp_path / "tracker.db"
    conn = open_db(db)
    conn.execute("CREATE TABLE kept (id INTEGER)")
    conn.close()
    night = run_night(db, tmp_path / "night", [{"prompt": "a barn list", "completion": "build the list"}], "3", "2")
    assert night["pairs"] == 1 and "9.3 forecast 3 actual 2" in night["note"] and night["restored"] is True
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    cli_night = subprocess.run(
        [sys.executable, "-m", "orchestrator.nightly", "--db", str(db), "--dest", str(tmp_path / "cli-night"),
         "--forecast", "3", "--actual", "2", "--pair", "a barn list=build the list"],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    assert cli_night.returncode == 0 and "9.3 forecast 3 actual 2" in cli_night.stdout
    assert (tmp_path / "cli-night" / "pairs.jsonl").is_file()
    assert subprocess.run([sys.executable, "-m", "orchestrator.nightly"], cwd=ROOT, env=env).returncode != 0
    assert write_pairs([{"prompt": "a", "completion": "b"}], tmp_path / "one.jsonl") == 1
    plist = (ROOT / "launchd" / "com.studio.nightly.plist").read_text()
    assert "com.studio.nightly" in plist and "orchestrator.nightly" in plist and len(plist.splitlines()) < 300
    sync_plist = (ROOT / "launchd" / "com.studio.sync.plist").read_text()
    assert "com.studio.sync" in sync_plist and len(sync_plist.splitlines()) < 300
    studio, httpd, base = boot(tmp_path)
    try:
        sent = send_invites(studio.unit.conn, "haybarn")
        assert [row["account"] for row in sent][:3] == list(FAMILY) and len(sent) == 5
        custom = send_invites(studio.unit.conn, "vet", family=("ann",), others=("bo",))
        assert [row["account"] for row in custom] == ["ann", "bo"] and custom[0]["family"] == 1
        recorded = record_session(studio.unit.conn, "haybarn", ["buy"], "pay", "the total", tmp_path / "tests")
        assert recorded["requests"][0]["session_id"] == recorded["session"]
        assert Path(recorded["test"]).read_text().startswith("def test_pay_was_abandoned")
        assert intake_signal(studio, "complaint", False, False, "noise") is None
        item = intake_signal(studio, "failed_journey", True, False, "the pay journey failed")
        assert intake_signal(studio, "wrong_answer", True, False, "a wrong answer")
        assert intake_signal(studio, "promise_alert", False, True, "the promise alert")
        fixed = repair(studio, item, NOW)
        assert fixed["shipped"] is True and any(part.startswith("B25") for part in fixed["path"])
        assert any(part.startswith("N-01") for part in fixed["path"])
        assert next(row for row in studio.inbox.items() if row["id"] == item)["status"] == "done"
        assert "noticed 1 of 2" in correction_rates(1, 2, 1) and "fixed 1 of 2" in correction_rates(1, 2, 1)
        quiet = reply_gate(studio.unit.conn, "what is the total", None, "kimi-k3.1-pro")
        assert quiet["reply"] == "I do not know yet" and quiet["item"]
        reply_gate(studio.unit.conn, "what is two and two", "5", "kimi-k3.1-pro")
        graded = grade_night(studio.unit.conn, "deepseek-v4.1-flash:1214", "4")
        assert any(row["wrong"] == 1 for row in graded)
        from orchestrator.db.part2_store import replies
        stored = replies(studio.unit.conn)
        assert any(row["graded_by"] == "deepseek-v4.1-flash:1214" and row["wrong"] == 1 for row in stored)
        assert abstain_rate(studio.unit.conn).startswith("abstain ")
        spoken = call(base, "POST", "/api/harness/speak", {"sentence": "Andy, turn on a harness for inspector", "now": NOW})[1]
        worse = call(base, "POST", "/api/harness/worse", {"id": spoken["id"]})[1]
        assert worse["row"]["active"] == 0 and worse["line"].startswith("Harness off")
        studio.loops.add_incident("inc-1", "hay", NOW, "loop")
        refused = call(base, "POST", "/api/incidents/inc-1/close", {"closed_at": NOW})
        assert refused[0] == 409
        studio.loops.add_run("run-old", "studio-self-watch", "2020-01-01T00:00:00", 1, "fine", 0, "out", None)
        assert report(studio, datetime.fromisoformat(NOW)) == "RED"
    finally:
        httpd.shutdown()


def test_asks_report_and_sync(tmp_path):
    studio, httpd, _base = boot(tmp_path)
    try:
        conn = studio.unit.conn
        save_ship(conn, {
            "id": "rel-1", "pull_request": "http://127.0.0.1/pr/1", "merge_commit": "abc", "live_build": "build-1",
            "database_changes": "0056_part2.sql", "backup": "backup.db", "three_way": "green", "matched_at": NOW, "status": "Done",
        })
        stored = ship(conn, "rel-1")
        assert stored["status"] == "Done" and stored["pull_request"] and stored["backup"] and stored["three_way"]
        save_measure(conn, "stress", "same", "10")
        try:
            save_measure(conn, "stress", "same", "11")
            raise AssertionError("a changed result was stored")
        except ValueError as exc:
            assert "unchanged inputs" in str(exc)
        file_asks(conn, [
            {"id": "a1", "n": 1, "kind": "gear3", "deadline": "2026-12-20", "recommendation": "ship Friday", "status": "waiting", "owner_only": 0},
            {"id": "a2", "n": 2, "kind": "gear3", "deadline": "2026-12-18", "recommendation": "raise the price", "status": "waiting", "owner_only": 0},
            {"id": "a3", "n": 3, "kind": "gear3", "deadline": "2026-12-30", "recommendation": "wait", "status": "waiting", "owner_only": 0},
            {"id": "tech", "n": 4, "kind": "technical", "deadline": "2026-12-18", "recommendation": "use sqlite", "status": "waiting", "owner_only": 0},
        ])
        asked = next_question(conn, True, NOW)
        assert asked["count"] == 1 and asked["asked"] == "a2" and asked["line"].startswith("raise the price")
        assert all(row["kind"] != "technical" or row["status"] == "defaulted" for row in asks(conn))
        away = next_question(conn, False, NOW)
        assert away["count"] == 1 and away["asked"] is None and away["line"].startswith("2 waiting")
        file_asks(conn, [
            {"id": "old", "n": 5, "kind": "note", "deadline": None, "recommendation": "later", "asked_at": "2026-12-01T15:00:00", "status": "asked", "owner_only": 0, "ask_count": 1},
            {"id": "owner", "n": 6, "kind": "price", "deadline": None, "recommendation": "keep", "asked_at": "2026-12-01T15:00:00", "status": "asked", "owner_only": 1, "ask_count": 1},
            {"id": "due", "n": 7, "kind": "note", "deadline": "2026-12-19", "recommendation": "ship", "asked_at": "2026-12-01T15:00:00", "status": "asked", "owner_only": 0, "ask_count": 1},
        ])
        parked = park_old(conn, NOW)
        assert parked == ["old"]
        assert next(row for row in asks(conn) if row["id"] == "owner")["status"] == "asked"
        assert close_done(conn, "done 3") == "a3"
        file_asks(conn, [{"id": "card", "n": 8, "kind": "card", "recommendation": "the red card", "status": "discarded", "owner_only": 0}])
        once = next_question(conn, True, NOW)
        assert "discarded" in once["line"]
        again = next_question(conn, True, NOW)
        assert again["asked"] != "card"
        assert choose_way(["owner_session", "api"])["way"] == "api"
        card = choose_way(["owner_session"])
        assert card["card"] == "Create a key or service account"
        assert len(OWNER_ONLY) == 9
        seed_report(
            conn,
            {"day": "2026-12-10", "heard": 4, "started": 1, "shipped": 1, "parked": 0, "gear2": 3, "questions": 1, "open_defaults": 1, "guessed": 0, "marked_wrong": 1, "messages": 7},
            [("m1", 2, 2), ("m2", 2, 1)],
            [("r1", "barn", 0), ("r2", "barn", 1)],
            [("c1", 0), ("c2", 0), ("c3", 1)],
        )
        for day in range(11, 17):
            seed_report(conn, {"day": f"2026-12-{day}", "heard": 3, "started": 1, "shipped": 1, "parked": 0, "gear2": 0, "questions": 0, "open_defaults": 0, "guessed": 0, "marked_wrong": 0, "messages": 1}, [], [], [])
        lines = report_lines(conn)
        assert lines["line14"] == 2
        assert lines["coverage"] == 1
        assert lines["reading"][0]["right_count"] == 1
        assert lines["threshold"] == 45
        assert lines["heard_ahead"] == "Heard is running ahead of shipped."
        first = lines["line15"][0]
        assert first["heard"] == 4 and first["shipped"] == 1
        assert "playbooks" in COPIED and "inbox" not in COPIED
        write_copied(conn, "playbooks", "p1", 1, {"name": "feed"})
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        offline = subprocess.run(
            [sys.executable, "-m", "orchestrator.sync_batch", "--db", str(studio.db_path), "--offline"],
            cwd=ROOT, env=env, capture_output=True, text=True,
        )
        assert offline.returncode == 0 and json.loads(offline.stdout)["applied"] == 0
        def down(_rows):
            raise ConnectionError("offline")

        waiting = sync_once(conn, down)
        assert waiting["applied"] == 0 and waiting["waiting"] == [1] and waiting["error"] == "ConnectionError"
        applied = sync_once(conn)
        assert applied["order"] == [1] and applied["applied"] == 1
        again = sync_once(conn)
        assert again["applied"] == 0
        assert compare_digests(studio, "playbooks", "same", "same") is None
        item = compare_digests(studio, "playbooks", "aaa", "bbb")
        assert item and any("Broken playbooks" in row["text"] for row in studio.inbox.items())
        replayed = sync_once(conn)
        assert replayed["applied"] == 0 and replayed["order"] == [1]
        try:
            require_profile(None)
            raise AssertionError("a missing profile was accepted")
        except ValueError as exc:
            assert "wheel" in str(exc)
        require_profile("wheel")
    finally:
        httpd.shutdown()


def test_upstream_canary_leaves_the_live_folder(tmp_path):
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    subprocess.run(["git", "init", str(upstream)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(upstream), "config", "user.email", "studio@example.com"], check=True)
    subprocess.run(["git", "-C", str(upstream), "config", "user.name", "Studio"], check=True)
    (upstream / "contract.txt").write_text("widget\n")
    subprocess.run(["git", "-C", str(upstream), "add", "contract.txt"], check=True)
    subprocess.run(["git", "-C", str(upstream), "commit", "-m", "contract"], check=True, capture_output=True)
    live = tmp_path / "live"
    live.mkdir()
    (live / "keep.txt").write_text("same\n")
    green = canary(upstream, live, False)
    assert green["recorded"] == "green" and green["live_unchanged"] is True
    assert (live / "keep.txt").read_text() == "same\n"
    red = canary(upstream, live, True)
    assert red["recorded"] == "red" and red["live_unchanged"] is True
    clean = tmp_path / "clean"
    (clean / "host").mkdir(parents=True)
    (clean / "host" / "readme.txt").write_text("studio widgets\n")
    assert check_patch(clean, ROOT / "patches" / "studio_ui.patch")["ok"] is True
