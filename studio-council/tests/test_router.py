import sqlite3
import unittest
from pathlib import Path

from orchestrator.cloud_seats import GROUNDING_MODEL, MODELS, chair_model
from orchestrator.router import LOCAL, VISION, cautious, pick

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0018_router.sql"


def cell():
    return [{"model": model, "passed": 40, "n": 50} for model in MODELS]


class RouterTest(unittest.TestCase):
    def test_pick_rules(self):
        self.assertLess(cautious(3, 3), cautious(45, 50))
        up = set(MODELS)
        daytime = [pick(cell(), risk="low", needs_vision=False, cloud_up=up, council="ceo", offline=False, index=i) for i in range(1000)]
        self.assertTrue(all(row["model"] in up for row in daytime))
        self.assertTrue(all(row["model"] != GROUNDING_MODEL for row in daytime))
        self.assertTrue(all(row["model"] != chair_model("ceo") for row in daytime))
        explore = sum(1 for row in daytime if row["rule"] == "explore")
        self.assertTrue(80 <= explore <= 120)
        medium = [pick(cell(), risk="medium", needs_vision=False, cloud_up=up, council="ceo", offline=False, index=i) for i in range(20)]
        self.assertTrue(all(row["rule"] != "explore" for row in medium))
        down = pick(cell(), risk="low", needs_vision=False, cloud_up=set(), council="ceo", offline=False, index=1)
        self.assertEqual(down, {"model": LOCAL, "rule": "failover"})
        offline = pick(cell(), risk="low", needs_vision=False, cloud_up=up, council="ceo", offline=True, index=1)
        self.assertEqual(offline["rule"], "offline")
        self.assertNotEqual(offline["model"], GROUNDING_MODEL)
        vision = pick(cell(), risk="low", needs_vision=True, cloud_up=up, council="ceo", offline=False, index=1)
        self.assertEqual(vision["model"], VISION)
        skipped = pick(cell(), risk="high", needs_vision=False, cloud_up=up - {MODELS[0]}, council="office", offline=False, index=3)
        self.assertEqual(skipped["rule"], "capacity")
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        self.assertEqual(
            [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")],
            ["route_log", "routes"],
        )


if __name__ == "__main__":
    unittest.main()
