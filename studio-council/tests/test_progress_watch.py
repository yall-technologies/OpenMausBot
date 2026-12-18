import sqlite3
import unittest
from pathlib import Path

from orchestrator.progress_watch import INTERRUPT, brief_with_timebox, plan_lines, tick_plan, watch
from orchestrator.step_tracker import record

ROOT = Path(__file__).resolve().parents[1]
STEPS = ROOT / "db" / "migrations" / "0011_trackers.sql"
LEDGER = ROOT / "db" / "migrations" / "0019_owner_ledger.sql"
TERMS = ROOT / "db" / "migrations" / "0019b_owner_terms.sql"


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(LEDGER.read_text())
    conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
    conn.executescript(TERMS.read_text())
    conn.executescript(STEPS.read_text())
    record(conn, "app", "item", 4, "failed", "2026-12-18T00:00:00Z", None)
    return conn


class ProgressWatchTest(unittest.TestCase):
    def test_interrupt_checkpoint_and_fresh_attempt(self):
        conn = db()
        self.assertTrue(conn.execute("SELECT step FROM step_runs WHERE item_id = 'item'").fetchone())
        early = watch(conn, "item", timebox=12, elapsed=4, artifacts=[], calls=["same"], marked_at="2026-12-18T00:04:00Z")
        self.assertEqual(early["line"], INTERRUPT)
        self.assertFalse(early["halt"])
        half = watch(conn, "item", timebox=12, elapsed=6, artifacts=["file"], calls=["same"], marked_at="2026-12-18T00:06:00Z")
        self.assertEqual(half["checkpoint"], "on track")
        fresh = watch(conn, "item", timebox=12, elapsed=1, artifacts=[], calls=["fail", "fail", "fail"], marked_at="2026-12-18T00:07:00Z")
        self.assertTrue(fresh["fresh"])
        self.assertTrue(fresh["ended"])
        expired = watch(conn, "item", timebox=12, elapsed=12, artifacts=["file"], calls=["fail"], marked_at="2026-12-18T00:12:00Z")
        self.assertFalse(expired["halt"])
        self.assertIn("shipped", expired["report"])
        self.assertEqual(expired["timebox"], 12)
        with self.assertRaises(ValueError):
            plan_lines("\n".join(f"line {n}" for n in range(11)))
        with self.assertRaises(ValueError):
            tick_plan(None, False)
        tick_plan("proof-1", True)
        self.assertEqual(brief_with_timebox({"goal": "ship"}, [25])["timebox_minutes"], 25)
        kinds = {row[0] for row in conn.execute("SELECT kind FROM progress_marks")}
        self.assertIn("interrupt", kinds)
        self.assertIn("checkpoint", kinds)
        self.assertIn("fresh", kinds)


if __name__ == "__main__":
    unittest.main()
