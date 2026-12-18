"""Planner tables and the seeded estimates."""

import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.db.apply_sql import apply_dir
from orchestrator.paths import ROOT

MIGRATIONS = ROOT / "db" / "migrations"
SEED = ROOT / "db" / "seeds" / "task_estimates.csv"


class PlannerTablesTest(unittest.TestCase):
    def test_tables_and_seed(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = sqlite3.connect(Path(raw) / "tracker.db")
            apply_dir(conn, MIGRATIONS, ["0024_planner.sql", "0028_plan_graph.sql"])
            conn.execute(
                "INSERT INTO plan_nodes (id, level, workspace, title) VALUES ('mission', 'mission', NULL, 'One idea')"
            )
            conn.execute(
                "INSERT INTO plan_nodes (id, parent_id, level, workspace, title, kind, p50_min, p90_min) VALUES ('t1', 'mission', 'task', 'barn', 'Stock', 'screen', 60, 120)"
            )
            conn.execute(
                "INSERT INTO plan_nodes (id, parent_id, level, workspace, title, kind, p50_min, p90_min) VALUES ('t2', 'mission', 'task', 'feed', 'Alert', 'screen', 60, 120)"
            )
            conn.execute("INSERT INTO plan_edges (from_id, to_id, kind) VALUES ('t1', 't2', 'needs')")
            names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
            for name in ("task_estimates", "task_actuals", "forecasts", "plan_nodes", "plan_edges", "plan_baselines", "plan_signals", "capacity", "plan_tasks"):
                self.assertIn(name, names)
            with SEED.open() as handle:
                for row in csv.DictReader(handle):
                    conn.execute(
                        "INSERT INTO task_estimates (kind, p50_min, p90_min, samples, source) VALUES (?, ?, ?, ?, ?)",
                        (row["kind"], row["p50_min"], row["p90_min"], row["samples"], row["source"]),
                    )
            self.assertEqual(conn.execute("SELECT count(*) FROM task_estimates").fetchone()[0], 11)
            view = conn.execute("SELECT id, workspace FROM plan_tasks ORDER BY id").fetchall()
            self.assertEqual([row[0] for row in view], ["t1", "t2"])
            forward = conn.execute("SELECT to_id FROM plan_edges WHERE from_id = 't1'").fetchone()[0]
            backward = conn.execute("SELECT from_id FROM plan_edges WHERE to_id = 't2'").fetchone()[0]
            self.assertEqual(forward, "t2")
            self.assertEqual(backward, "t1")
            self.assertFalse((ROOT / "mission.md").exists())
            conn.close()


if __name__ == "__main__":
    unittest.main()
