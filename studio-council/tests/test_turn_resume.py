import sqlite3
import unittest
from pathlib import Path

from orchestrator.turn_resume import resend, run_stage, stand_in

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019c_track1_core.sql"


class TurnResumeTest(unittest.TestCase):
    def test_retry_stand_in_and_resend(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        calls = {"n": 0}

        def killed():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("killed")
            return "kept"

        first = run_stage(conn, "turn", 1, "A", "deepseek-v4.1-flash:1214", killed)
        self.assertTrue(first["ran"])
        self.assertEqual(first["tries"], 2)
        second = run_stage(conn, "turn", 1, "A", "deepseek-v4.1-flash:1214", killed)
        self.assertFalse(second["ran"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM turn_stages").fetchone()[0], 1)
        seated = {"kimi-k3.1-pro", "minimax-m3.1-flash", "glm-5.4"}
        replacement = stand_in("deepseek-v4.1-flash:1214", seated)
        self.assertEqual(replacement["substitute_for"], "deepseek-v4.1-flash:1214")
        models = seated | {replacement["model"]}
        self.assertEqual(len(models), 4)
        started = resend(conn, "thread", "message")
        run_stage(conn, started["turn_id"], 1, "B", "kimi-k3.1-pro", lambda: "ok")
        again = resend(conn, "thread", "message")
        self.assertEqual(again["turn_id"], started["turn_id"])
        self.assertFalse(again["started"])


if __name__ == "__main__":
    unittest.main()
