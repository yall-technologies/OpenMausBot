import sqlite3
import unittest
from pathlib import Path

from orchestrator.term_targets import load_sets

LEDGER = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019_owner_ledger.sql"
TERMS = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019b_owner_terms.sql"
TARGETS = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019d_desks_terms.sql"
EXPECTED = {
    "handle it": {"do everything in the studio space", "bring the owner-only step as a card"},
    "fix it": {"do everything in the studio space", "bring the owner-only step as a card"},
    "just do it": {"do everything in the studio space", "bring the owner-only step as a card"},
    "clean it up": {"do everything in the studio space", "bring the owner-only step as a card"},
    "all the bots": {"apply a rule to each", "report on all", "wake all now"},
    "the fleet": {"apply a rule to each", "report on all", "wake all now"},
    "my Drive": {"name the one chosen", "search covers all"},
    "my computer": {"name the one chosen", "search covers all"},
    "through the computer": {"name the one chosen", "search covers all"},
    "check my email": {"read every inbox", "name each inbox read", "name each inbox unread"},
    "signed in": {"check the claim live", "name the account"},
    "the keys": {"public key", "service key", "secret", "database password"},
    "delete those": {"pause", "never remove unless he says remove"},
    "done": {"the done_when test passed"},
}


class TermTargetTest(unittest.TestCase):
    def test_seven_phrases_load_and_the_batch_puts_deadlines_first(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
        conn.executescript(TERMS.read_text())
        conn.executescript(TARGETS.read_text())
        loaded = load_sets(conn)
        for heard, targets in EXPECTED.items():
            self.assertEqual(loaded[heard], targets, heard)
        conn.execute("INSERT INTO owner_waiting (id, needed_by, created_at, recommendation) VALUES ('late', NULL, '2026-12-01T00:00:00Z', 'wait')")
        conn.execute("INSERT INTO owner_waiting (id, needed_by, created_at, recommendation) VALUES ('due', '2026-12-20', '2026-12-18T00:00:00Z', 'send')")
        conn.execute("INSERT INTO owner_waiting (id, needed_by, created_at, recommendation) VALUES ('sooner', '2026-12-19', '2026-12-18T00:00:00Z', 'send first')")
        order = [row[0] for row in conn.execute("SELECT id FROM v_owner_batch")]
        self.assertEqual(order, ["sooner", "due", "late"])
        columns = {row[1] for row in conn.execute("PRAGMA table_info(key_registry)")}
        self.assertTrue({"proves_as", "proved_at"} <= columns)
        self.assertIn("item_id", {row[1] for row in conn.execute("PRAGMA table_info(loop_cursors)")})


if __name__ == "__main__":
    unittest.main()
