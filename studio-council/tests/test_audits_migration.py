import sqlite3
import unittest
from pathlib import Path

from orchestrator.db.daily_health import save_day

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0013_audits.sql"


class AuditsMigrationTest(unittest.TestCase):
    def test_0013_creates_audits_and_receives_a_daily_row(self):
        self.assertLessEqual(len(SQL.read_text().splitlines()), 300)
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        conn.executescript(SQL.read_text())
        columns = [row[1] for row in conn.execute("PRAGMA table_info(audits)")]
        self.assertEqual(
            columns,
            ["id", "workspace", "started_by", "trigger", "state", "cause_id", "report_path", "started_at", "ended_at"],
        )
        save_day(conn, "2026-12-18", "GREEN", "the gate passed", "2026-12-18T06:30:00-07:00")
        row = conn.execute("SELECT verdict, body FROM daily_health WHERE day = '2026-12-18'").fetchone()
        self.assertEqual(row, ("GREEN", "the gate passed"))
        conn.close()


if __name__ == "__main__":
    unittest.main()
