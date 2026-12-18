"""Local audit: words pause one workspace, the report is one screen, and a third signature starts one."""

import os
import stat
import tempfile
import time
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.db import audit_io, night_io
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.local_audit import expire, match, resume, scan, start, take

ROOT = Path(__file__).resolve().parents[1]


def _splitter(_text: str) -> dict:
    raise AssertionError("the splitter ran")


class LocalAuditTest(unittest.TestCase):
    def test_words_pause_only_the_named_workspace_and_the_report_is_complete(self):
        self.assertEqual(match("local audit studiohello"), "studiohello")
        self.assertEqual(match("audit this barnws"), "barnws")
        self.assertEqual(match("stop and audit barnws"), "barnws")
        self.assertEqual(take("local audit studiohello", _splitter), {"audit": "studiohello"})
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            for slug in ("studiohello", "otherws"):
                insert_workspace(conn, slug, slug, slug, str(studio / slug), f"branch-{slug}", NOW)
            night_io.plant_failure(conn, {
                "ref": "audittool", "text": "the tool timed out", "signature": "timeout",
                "skipped": True, "with_check": True, "memory": False,
            }, str(studio / "audittool"), NOW)
            conn.execute("UPDATE open_failures SET workspace = 'studiohello' WHERE failure_ref = 'audittool'")
            conn.execute("UPDATE milestones SET workspace = 'studiohello' WHERE id = 'audittoolms'")
            conn.execute("UPDATE workspaces SET slug = 'audittool' WHERE slug = 'audittool'")
            omb = directory / "omb"
            (omb / "bin").mkdir(parents=True)
            script = omb / "bin" / "omb"
            script.write_text("#!/bin/sh\necho \"$@\" > \"$OMB_DIR/called\"\n")
            script.chmod(script.stat().st_mode | stat.S_IEXEC)
            os.environ["OMB_DIR"] = str(omb)
            try:
                began = time.monotonic()
                result = start(conn, studio, "studiohello", NOW, "owner")
                self.assertLess(time.monotonic() - began, 5)
            finally:
                os.environ.pop("OMB_DIR", None)
            self.assertEqual(result["audits"][0]["workspace"], "studiohello")
            self.assertIn("Paused studiohello", result["line"])
            self.assertTrue(audit_io.paused(conn, "studiohello"))
            self.assertFalse(audit_io.paused(conn, "otherws"))
            self.assertIn("bots interrupt studiohello", (omb / "called").read_text())
            page = Path(result["audits"][0]["report"]).read_text()
            for part in ("timeline:", "step compliance:", "replay:", "drift:", "last five:", "what is going wrong:", "why:", "fixes:", "revised plan:", "next:", "Say right, partly or wrong."):
                self.assertIn(part, page)
            self.assertIn("tool", page)
            resumed = resume(conn, result["audits"][0]["id"], "2026-12-18 01:10:00")
            self.assertEqual(resumed["status"], "resumed")
            self.assertFalse(audit_io.paused(conn, "studiohello"))
            held = start(conn, studio, "otherws", NOW, "owner")
            self.assertEqual(resume(conn, held["audits"][0]["id"], NOW, "hold")["status"], "held")
            self.assertTrue(audit_io.paused(conn, "otherws"))
            conn.close()

    def test_three_signatures_two_wrongs_a_complaint_and_a_trigger_each_start_one(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            for slug in ("barnws", "wrongws", "saidws"):
                insert_workspace(conn, slug, slug, slug, str(studio / slug), f"branch-{slug}", NOW)
            conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('barnms', 'barnws', 1, 'barn')")
            for index in range(3):
                conn.execute(
                    "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, failure_signature, created_at)"
                    " VALUES (?, 'barnms', 1, 'check', 1, 'out', 'same-signature', ?)",
                    (f"gate{index}", f"2026-12-18 01:0{index}:00"),
                )
            night_io.plant_failure(conn, {
                "ref": "wrongtool", "text": "wrong twice", "signature": "timeout",
                "skipped": False, "with_check": True, "memory": False,
            }, str(studio / "wrongtool"), NOW)
            conn.execute("UPDATE open_failures SET workspace = 'wrongws' WHERE failure_ref = 'wrongtool'")
            for index in (1, 2):
                conn.execute("INSERT INTO inbox_raw (message_id, text, created_at) VALUES (?, 'wrong', ?)", (f"wmsg{index}", NOW))
                conn.execute(
                    "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at)"
                    " VALUES (?, ?, 'item', 'wrongtoolitem', 'wrong', 'one_word', 'wrong', ?)",
                    (f"wverd{index}", f"wmsg{index}", f"2026-12-18 02:0{index}:00"),
                )
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, about, times_said, last_said_at)"
                " VALUES ('said3', 'wmsg1', 'again', 'saidws', 3, ?)",
                (NOW,),
            )
            conn.execute(
                "INSERT INTO reaudit_triggers (id, name, detail, created_at) VALUES ('trig1', 'cause_not_found', '11/100', ?)",
                (NOW,),
            )
            first = scan(conn, studio, NOW)
            second = scan(conn, studio, NOW)
            self.assertGreaterEqual(len(first), 3)
            self.assertEqual(second, [])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits WHERE trigger LIKE 'signature%'").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits WHERE trigger = 'two wrong verdicts'").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits WHERE trigger LIKE 'complaint%'").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits WHERE trigger LIKE 'reaudit%'").fetchone()[0], 1)
            conn.close()

    def test_the_twenty_first_minute_escalates_and_targets_follow_the_rule(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            (studio / "control" / "prompts").mkdir(parents=True)
            conn = connect(directory)
            for slug in ("namedws", "intakews", "failedws"):
                insert_workspace(conn, slug, slug, slug, str(studio / slug), f"branch-{slug}", NOW)
            conn.execute(
                "INSERT INTO events (id, workspace, milestone, kind, created_at) VALUES ('in1', 'intakews', NULL, 'intake', ?)",
                (NOW,),
            )
            self.assertEqual(start(conn, studio, "namedws", NOW, "owner")["audits"][0]["workspace"], "namedws")
            self.assertEqual(start(conn, studio, "missingname", NOW, "owner")["audits"][0]["workspace"], "intakews")
            conn.execute("UPDATE events SET state = 'done' WHERE kind = 'intake'")
            night_io.plant_failure(conn, {
                "ref": "failtool", "text": "failed last", "signature": "timeout",
                "skipped": False, "with_check": True, "memory": False,
            }, str(studio / "failtool"), NOW)
            conn.execute("UPDATE open_failures SET workspace = 'failedws' WHERE failure_ref = 'failtool'")
            conn.execute("DELETE FROM events WHERE kind = 'intake'")
            self.assertEqual(start(conn, studio, "", NOW, "owner")["audits"][0]["workspace"], "failedws")
            conn.execute("UPDATE audits SET state = 'resumed'")
            everything = start(conn, studio, "everything", "2026-12-18 03:00:00", "owner")
            self.assertEqual(len(everything["audits"]), len(audit_io.workspaces(conn)))
            running = conn.execute("SELECT id FROM audits WHERE state = 'running' LIMIT 1").fetchone()[0]
            self.assertEqual(expire(conn, studio, running, "2026-12-18 01:20:00")["status"], "running")
            late = expire(conn, studio, running, "2026-12-18 03:21:00")
            self.assertEqual(late["status"], "escalated")
            self.assertEqual(conn.execute("SELECT kind FROM escalations").fetchone()[0], "andy")
            self.assertIsNotNone(conn.execute("SELECT id FROM improvements WHERE proposer = 'local_audit'").fetchone())
            conn.close()


if __name__ == "__main__":
    unittest.main()
