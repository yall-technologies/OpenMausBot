import sqlite3
import unittest
from pathlib import Path

from orchestrator.complaints import file_complaint
from orchestrator.verdicts import record

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0011_trackers.sql"


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SQL.read_text())
    return conn


class VerdictTest(unittest.TestCase):
    def test_wrong_after_a_shipped_note_is_one_counted_row(self):
        conn = db()
        self.assertTrue(record(conn, "m1", "item-1", "wrong", "2026-12-18T00:00:00Z"))
        row = conn.execute("SELECT target_id, verdict, counted FROM owner_verdicts").fetchone()
        self.assertEqual(row, ("item-1", "wrong", 1))

    def test_profanity_alone_is_not_counted(self):
        conn = db()
        self.assertFalse(record(conn, "m2", "item-1", "damn shit", "2026-12-18T00:00:00Z"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM owner_verdicts").fetchone()[0], 0)

    def test_same_complaint_twice_then_a_fixed_one_recurs(self):
        conn = db()
        file_complaint(conn, "the export is broken", "2026-12-18T00:00:00Z")
        file_complaint(conn, "export is broken", "2026-12-18T00:01:00Z")
        row = conn.execute("SELECT times_said, status FROM complaints").fetchone()
        self.assertEqual(row[0], 2)
        conn.execute("UPDATE complaints SET status = 'fixed'")
        file_complaint(conn, "the export is broken", "2026-12-18T00:02:00Z")
        self.assertEqual(conn.execute("SELECT status FROM complaints").fetchone()[0], "recurred")


if __name__ == "__main__":
    unittest.main()
