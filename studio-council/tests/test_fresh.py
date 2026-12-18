import hashlib
import tempfile
import unittest
from pathlib import Path

import sqlite3

from orchestrator.db.agent_cursor import save_cursor
from orchestrator.db.doc_versions import current_hash
from orchestrator.ledger_writer import add
from orchestrator.state_check import TTL, catch_up, consider, remember_file, reread

LEDGER = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019_owner_ledger.sql"
FRESH = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019e_fresh_state.sql"


class FreshTest(unittest.TestCase):
    def test_a_stale_fact_is_rechecked_and_a_new_bot_gets_the_card(self):
        self.assertEqual(TTL, {"live": 60, "daily": 86400, "stable": 7 * 24 * 3600})
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
        conn.executescript(FRESH.read_text())
        from orchestrator.db.state_facts import save_fact
        save_fact(conn, "job", "down", "2026-12-18T00:00:00", "python3 -c 'print(1)'", 60)
        checked = consider(conn, "job", "2026-12-18T00:01:01", lambda command: "up")
        self.assertTrue(checked["rechecked"])
        self.assertEqual(checked["value"], "up")
        save_fact(conn, "job", "down", "2026-12-18T00:00:00", "python3 -c 'print(1)'", 60)

        def fail(command):
            raise OSError(command)

        aged = consider(conn, "job", "2026-12-18T00:01:01", fail)
        self.assertTrue(aged["aged"])
        self.assertIn("as of 2026-12-18T00:00:00", aged["value"])
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "spec.md"
            path.write_text("hash B\n")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            remember_file(conn, "spec.md", digest, "2026-12-18T00:02:00")
            self.assertEqual(current_hash(conn, "spec.md"), digest)
            opened = reread(path, "hash-A")
            self.assertTrue(opened["reread"])
            self.assertEqual(opened["hash"], digest)
            self.assertFalse(opened["model_called"])
        first = add(conn, "building.goal", "Build the studio", "Build the studio", "Build the studio", "fact", "2026-12-18T00:00:00")
        second = add(conn, "models.order", "Cloud first", "Cloud first", "Cloud first", "fact", "2026-12-18T00:01:00")
        card = "What we are building and why: Build the studio"
        fresh = catch_up(conn, "engineering", card, "2026-12-18T00:02:00")
        self.assertTrue(fresh["before_call"])
        self.assertEqual(fresh["card"], card)
        self.assertEqual([row["id"] for row in fresh["rows"]], [first, second])
        save_cursor(conn, "engineering", fresh["rows"][0]["seq"], "2026-12-18T00:02:00")
        later = catch_up(conn, "engineering", card, "2026-12-18T00:03:00")
        self.assertEqual([row["id"] for row in later["rows"]], [second])
        conn.close()


if __name__ == "__main__":
    unittest.main()
