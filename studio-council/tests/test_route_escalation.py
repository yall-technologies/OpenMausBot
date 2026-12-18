import sqlite3
import unittest
from pathlib import Path

from orchestrator.router import heal_model, move_level, opening_level, record_choice

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0018_router.sql"
LADDER = ["glm-5.4", "kimi-k3.1-pro", "minimax-m3.1-flash"]


class RouteEscalationTest(unittest.TestCase):
    def test_heal_starts_at_the_top_and_never_moves_down(self):
        self.assertEqual(opening_level("high", len(LADDER)), 0)
        self.assertEqual(heal_model(LADDER, 2, 1), "minimax-m3.1-flash")
        self.assertEqual(heal_model(LADDER, 2, 2), "kimi-k3.1-pro")
        self.assertEqual(move_level(1, 0), 0)
        with self.assertRaises(ValueError):
            move_level(1, 2)
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        record_choice(conn, "e1", "2026-12-18T00:00:00Z", "2026-12-18T00:00:01Z", LADDER, "glm-5.4", "bar", 0)
        decided, candidates = conn.execute("SELECT decided_at, candidates_json FROM route_log").fetchone()
        self.assertLess(decided, "2026-12-18T00:00:01Z")
        for model in LADDER:
            self.assertIn(model, candidates)
        with self.assertRaises(ValueError):
            record_choice(conn, "e2", "2026-12-18T00:00:05Z", "2026-12-18T00:00:05Z", LADDER, "glm-5.4", "bar", 0)


if __name__ == "__main__":
    unittest.main()
