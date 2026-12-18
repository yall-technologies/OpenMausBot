import sqlite3
import unittest
from pathlib import Path

from orchestrator.db.router_vs_fixed import rows

ROUTER = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0018_router.sql"
VIEW = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019h_router_vs_fixed.sql"


class RouterVsFixedTest(unittest.TestCase):
    def test_the_view_counts_passes_and_cost_per_picked_model(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(ROUTER.read_text())
        conn.executescript(VIEW.read_text())
        conn.execute(
            "INSERT INTO route_log (id, decided_at, candidates_json, picked, rule, outcome, cost)"
            " VALUES ('a', '2026-12-18T00:00:00Z', '[]', 'glm-5.4', 'bar', 'pass_first', 2)"
        )
        conn.execute(
            "INSERT INTO route_log (id, decided_at, candidates_json, picked, rule, outcome, cost)"
            " VALUES ('b', '2026-12-18T00:01:00Z', '[]', 'glm-5.4', 'bar', 'fail', 1)"
        )
        conn.executescript(VIEW.read_text())
        found = rows(conn)
        self.assertEqual(found, [{"model": "glm-5.4", "turns": 2, "passed_first": 1, "cost": 3}])
        self.assertLess(VIEW.read_text().count("\n"), 300)
        conn.close()


if __name__ == "__main__":
    unittest.main()
