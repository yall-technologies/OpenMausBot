import sqlite3
import unittest
from pathlib import Path

from orchestrator.recall_judge import judge
from orchestrator.step_tracker import compliance, record

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0011_trackers.sql"


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SQL.read_text())
    return conn


class TrackerTest(unittest.TestCase):
    def test_eleven_steps_and_a_skipped_step_lowers_compliance(self):
        conn = db()
        for step in range(1, 12):
            status = "skipped" if step == 6 else "done"
            proof = None if step == 6 else f"proof-{step}"
            record(conn, "app", "item", step, status, f"2026-12-18T00:00:{step:02d}Z", proof)
        rows = conn.execute("SELECT step, status FROM step_runs ORDER BY step").fetchall()
        self.assertEqual([step for step, _status in rows], list(range(1, 12)))
        self.assertEqual(rows[5][1], "skipped")
        self.assertLess(compliance(conn, "item"), 1)

    def test_done_without_proof_is_refused(self):
        conn = db()
        with self.assertRaises(sqlite3.IntegrityError):
            record(conn, "app", "item", 1, "done", "2026-12-18T00:00:00Z", None)

    def test_used_memory_on_a_pass_is_a_hit(self):
        self.assertEqual(judge(True, True, False), "hit")


if __name__ == "__main__":
    unittest.main()
