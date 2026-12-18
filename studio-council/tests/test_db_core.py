import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from orchestrator.db.connect import connect
from orchestrator.db.insert_workspace import insert_workspace

ROOT = Path(__file__).resolve().parents[1] / "db" / "migrations"
CORE = ROOT / "0001_studio_core.sql"
CAUSE = ROOT / "0060_root_cause.sql"


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(CORE.read_text())
    conn.executescript(CAUSE.read_text())
    return conn


class DbCoreTest(unittest.TestCase):
    def test_done_review_coverage_and_escalation_rules(self):
        conn = db()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO inbox_items (id, kind, text, status, source_message_ids) VALUES ('i', 'task', 'x', 'done', 'm1')")
        conn.execute(
            "INSERT INTO workspaces (slug, title, summary, path, branch, created_at) VALUES ('app1', 'App', 'One', '/tmp/app', 'app/app1', '2026-12-18T00:00:00Z')"
        )
        conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('m1', 'app1', 1, 'First')")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reviews (id, milestone, attempt, reviewer, worker, verdict, reasons_json, created_at) VALUES ('r1', 'm1', 1, 'eng', 'eng', 'pass', 'ok', '2026-12-18T00:00:00Z')"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reviews (id, milestone, attempt, reviewer, worker, verdict, reasons_json, created_at) VALUES ('r2', 'm1', 1, 'qa', 'eng', 'not_applicable', '', '2026-12-18T00:00:00Z')"
            )
        conn.execute(
            "INSERT INTO reviews (id, milestone, attempt, reviewer, worker, verdict, reasons_json, created_at) VALUES ('r3', 'm1', 1, 'ceo', 'eng', 'pass', 'looked', '2026-12-18T00:00:00Z')"
        )
        conn.execute("INSERT INTO coverage_gaps (id, workspace, council) VALUES ('g1', 'app1', 'office')")
        missing = conn.execute("SELECT workspace, council FROM v_coverage_missing").fetchall()
        self.assertEqual(missing, [("app1", "office")])

    def test_twelve_writers_have_no_lock_errors(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "tracker.db"
            setup = connect(path)
            setup.executescript(CORE.read_text())
            setup.close()
            errors = []

            def write(number):
                try:
                    conn = connect(path)
                    insert_workspace(conn, f"app{number:02d}", "App", "One", f"/tmp/{number}", f"app/app{number:02d}", "2026-12-18T00:00:00Z")
                    conn.close()
                except Exception as exc:
                    errors.append(exc)

            threads = [threading.Thread(target=write, args=(number,)) for number in range(12)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(5)
            self.assertEqual(errors, [])
            check = connect(path)
            self.assertEqual(check.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0], 12)


if __name__ == "__main__":
    unittest.main()
