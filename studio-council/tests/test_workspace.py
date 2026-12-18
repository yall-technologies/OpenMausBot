import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.workspace import create
from orchestrator.workspace_guard import Escalation, inspect

MIGRATION = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0001_studio_core.sql"


class WorkspaceTest(unittest.TestCase):
    def test_second_create_returns_the_first_and_copies_do_not_get_deleted(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            planted = root / "horsegpt-copy"
            planted.mkdir()
            marker = planted / "keep.txt"
            marker.write_text("keep")
            with self.assertRaises(Escalation):
                inspect("horsegpt-copy", True)
            self.assertTrue(marker.exists())
            self.assertIsNone(inspect("node_modules", True))
            self.assertIsNone(inspect(".next", True))
            conn = sqlite3.connect(root / "tracker.db")
            conn.executescript(MIGRATION.read_text())
            first = create(conn, "idea1", "Idea", "One", "/tmp/idea", "app/idea1", "2026-12-18T00:00:00Z")
            second = create(conn, "idea1", "Other", "Two", "/tmp/other", "app/other", "2026-12-18T01:00:00Z")
            self.assertEqual(first["slug"], second["slug"])
            self.assertEqual(first["path"], second["path"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
