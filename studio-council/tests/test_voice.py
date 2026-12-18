"""The phone line reads, passes words on unchanged, and confirms a near name."""

import tempfile
import time
import unittest
from pathlib import Path

from plants import NOW, connect
from mcp.voice_tools import TOOLS, audit_report, pass_to_andy, report_today, start_local_audit, status
from orchestrator.andy_voice import bounded, handle, routes_to, settings
from orchestrator.name_confirm import act

ROOT = Path(__file__).resolve().parents[1]


class VoiceTest(unittest.TestCase):
    def test_a_near_name_is_confirmed_and_an_exact_name_is_not(self):
        names = ["barn manager"]
        near = act("born manager", names)
        exact = act("barn manager", names)
        self.assertEqual(near["confirm"], "Did you mean barn manager?")
        self.assertIsNone(near["action"])
        self.assertIsNone(exact["confirm"])
        self.assertEqual(exact["action"], "barn manager")

    def test_status_pass_deploy_and_the_five_tools(self):
        self.assertEqual(settings()["call_target"], "andy-voice")
        self.assertEqual(routes_to(settings()["call_target"]), "andy-voice")
        self.assertEqual(routes_to("ceo"), "council")
        self.assertIn("mlx_audio.server", settings()["start_command"])
        self.assertFalse(settings()["auto_speak"])
        self.assertEqual(len(TOOLS), 5)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            report = studio / "reports" / "daily" / "2026-12-18.md"
            report.parent.mkdir(parents=True)
            report.write_text("line one\nline two\n")
            conn = connect(directory)
            from orchestrator.db.insert_workspace import insert_workspace
            insert_workspace(conn, "barnws", "Barn", "the barn", str(studio / "barn"), "branch-barn", NOW)
            began = time.monotonic()
            heard = handle(conn, studio, "status?", NOW)
            self.assertLess(time.monotonic() - began, 5)
            self.assertIn("barnws", heard["spoken"])
            self.assertLessEqual(heard["spoken"].count("."), 3)
            passed = handle(conn, studio, "please ship the gate", NOW)
            self.assertEqual(passed["spoken"], "Andy's council has it, about a minute.")
            stored = conn.execute("SELECT text FROM inbox_raw").fetchone()[0]
            self.assertEqual(stored, "please ship the gate")
            pack = conn.execute("SELECT bot, message_id FROM context_packs").fetchone()
            self.assertEqual(pack["bot"], "ceo")
            self.assertEqual(pack["message_id"], passed["message_id"])
            self.assertEqual(conn.execute("SELECT result FROM grounding_log").fetchone()[0], "passed")
            deployed = handle(conn, studio, "yes, deploy it", NOW)
            self.assertFalse(deployed["merged"])
            self.assertTrue(deployed["link"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM approvals").fetchone()[0], 1)
            named = handle(conn, studio, "born manager", NOW, ["barn manager"])
            self.assertIn("Did you mean barn manager?", named["spoken"])
            self.assertIsNone(named["action"])
            top = report_today(studio, "2026-12-18")
            self.assertTrue(top.startswith("line one"))
            audit_id = start_local_audit(conn, "barnws", NOW)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits").fetchone()[0], 1)
            (studio / "reports" / "audit.md").write_text("the audit\n")
            conn.execute("UPDATE audits SET report_path = ? WHERE id = ?", (str(studio / "reports" / "audit.md"), audit_id))
            self.assertIn("the audit", audit_report(conn, audit_id))
            self.assertIn("barnws", status(conn, "barnws"))
            with self.assertRaises(ValueError):
                bounded("one. two. three. four.")
            message = pass_to_andy(conn, "same words", NOW)
            self.assertEqual(conn.execute("SELECT text FROM inbox_raw WHERE message_id = ?", (message,)).fetchone()[0], "same words")
            conn.close()


if __name__ == "__main__":
    unittest.main()
