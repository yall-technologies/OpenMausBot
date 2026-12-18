import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.cloud_seats import GROUNDING_MODEL, MODELS, chair_model
from orchestrator.db.insert_route_log import apply_live, finish_route, insert_labelled, panel
from orchestrator.db.router_vs_fixed import rows
from orchestrator.route_classify import KINDS, classify
from orchestrator.route_rules import (
    after_fallbacks, cell_model, change_setting, choose, default_model, enabled, hands_candidates,
    heal_step, high_open, ladder, local_pick, next_attempt, on_top_fail, plan_b, pools, qualify,
    rate_used, report_line, route_job, start_index, tune,
)
from orchestrator.router import LOCAL, VISION, cautious, move_level, pick

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0018_router.sql"
VIEW = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019h_router_vs_fixed.sql"
NOW = "2026-12-18T00:00:00Z"


def _cell():
    return [
        {"model": "glm-5.4", "passed": 48, "n": 50, "cost": 4, "seconds": 2},
        {"model": "deepseek-v4.1-flash:1214", "passed": 45, "n": 50, "cost": 9, "seconds": 2},
        {"model": "minimax-m3.1-flash", "passed": 44, "n": 50, "cost": 1, "seconds": 3},
        {"model": "kimi-k3.1-pro", "passed": 20, "n": 50, "cost": 1, "seconds": 1},
    ]


class RouteRulesTest(unittest.TestCase):
    def test_pools_candidates_and_local_conditions(self):
        found = pools()
        self.assertTrue(all(pool in {"cloud", "local"} for pool in found.values()))
        self.assertEqual(default_model(), "deepseek-v4.1-flash:1214")
        cloud = set(MODELS)
        daytime = hands_candidates("engineering", cloud)
        self.assertNotIn(chair_model("engineering"), daytime)
        self.assertNotIn(GROUNDING_MODEL, daytime)
        self.assertNotIn(LOCAL, daytime)
        self.assertTrue(all(found[model] == "cloud" for model in daytime))
        self.assertIn(LOCAL, hands_candidates("engineering", cloud, night=True))
        self.assertIn(LOCAL, hands_candidates("engineering", set(), offline=True))
        held = hands_candidates("engineering", cloud, memory_ok={model: model == "glm-5.4" for model in found})
        self.assertEqual(held, ["glm-5.4"])
        self.assertEqual(local_pick(night=True)["rule"], "night")
        self.assertEqual(local_pick(offline=True)["rule"], "offline")
        self.assertEqual(local_pick(cloud_up=set())["rule"], "failover")
        with self.assertRaises(ValueError):
            local_pick(cloud_up=cloud)
        picture = pick(_cell(), risk="low", needs_vision=True, cloud_up=cloud, council="engineering", offline=False, index=1)
        self.assertEqual(picture, {"model": VISION, "rule": "failover"})
        back = next_attempt(_cell(), "engineering", {"glm-5.4"})
        self.assertEqual(back["model"], "glm-5.4")
        self.assertNotEqual(back["model"], LOCAL)

    def test_bars_ties_cells_and_the_ladder(self):
        self.assertLess(cautious(3, 3), cautious(45, 50))
        low = qualify([{"model": "a", "passed": 40, "n": 50}, {"model": "b", "passed": 20, "n": 50}], "low")
        self.assertEqual([row["model"] for row in low], ["a"])
        high = qualify([{"model": "a", "passed": 48, "n": 50}, {"model": "b", "passed": 40, "n": 50}], "high")
        self.assertEqual([row["model"] for row in high], ["a"])
        none = choose([{"model": "a", "passed": 40, "n": 50, "cost": 3, "seconds": 1}, {"model": "b", "passed": 20, "n": 50, "cost": 1, "seconds": 1}], "high")
        self.assertEqual(none["model"], "a")
        tied = choose([
            {"model": "dear", "passed": 45, "n": 50, "cost": 9, "seconds": 2},
            {"model": "cheap", "passed": 44, "n": 50, "cost": 1, "seconds": 2},
        ], "low")
        self.assertEqual(tied["model"], "cheap")
        self.assertEqual(cell_model({"model": "exact", "n": 4}, {"model": "any", "n": 20}, "default"), "any")
        self.assertEqual(cell_model(None, None, "deepseek-v4.1-flash:1214"), "deepseek-v4.1-flash:1214")
        with self.assertRaises(ValueError):
            cell_model(None, None, "")
        order = [row["model"] for row in ladder(_cell())]
        self.assertEqual(order[0], "glm-5.4")
        self.assertLess(cautious(20, 50), cautious(48, 50))
        self.assertEqual(high_open("high", 4), 0)
        self.assertEqual(start_index(2, disagreed=True), 1)
        self.assertEqual(start_index(2, repeated=True), 1)
        names = ["glm-5.4", "kimi-k3.1-pro", "minimax-m3.1-flash"]
        self.assertEqual(heal_step(names, 2, 1), "minimax-m3.1-flash")
        self.assertEqual(heal_step(names, 2, 2), "kimi-k3.1-pro")
        self.assertEqual(plan_b(names), "glm-5.4")
        self.assertEqual(after_fallbacks(2, 2), 1)
        self.assertEqual(after_fallbacks(2, 1), 2)
        self.assertEqual(on_top_fail(0), "andy")
        with self.assertRaises(ValueError):
            move_level(1, 2)
        up = set(MODELS)
        explore = [pick([{"model": model, "passed": 40, "n": 50} for model in MODELS], risk="low", needs_vision=False, cloud_up=up, council="ceo", offline=False, index=i) for i in range(30)]
        self.assertTrue(any(row["rule"] == "explore" for row in explore))
        medium = pick([{"model": model, "passed": 40, "n": 50} for model in MODELS], risk="medium", needs_vision=False, cloud_up=up, council="ceo", offline=False, index=0)
        self.assertNotEqual(medium["rule"], "explore")
        down = pick([{"model": model, "passed": 40, "n": 50} for model in MODELS], risk="low", needs_vision=False, cloud_up=set(), council="ceo", offline=False, index=1)
        self.assertEqual(down["rule"], "failover")
        skipped = pick([{"model": model, "passed": 40, "n": 50} for model in MODELS], risk="high", needs_vision=False, cloud_up=up - {MODELS[1]}, council="ceo", offline=False, index=3)
        self.assertEqual(skipped["rule"], "capacity")
        self.assertNotEqual(skipped["model"], LOCAL)

    def test_labels_jobs_and_the_log(self):
        self.assertEqual(list(KINDS), list((
            "ui_component", "page", "api_route", "db_migration", "policy", "test_writing", "bug_fix",
            "refactor", "research", "copy", "data_report", "vision_check", "chore", "idea",
        )))
        labelled = classify("touch the migration", files=9, lines=401, image=True)
        self.assertEqual(labelled["risk"], "high")
        self.assertEqual(classify("a page", lines=401)["size"], "L")
        self.assertEqual(classify("a page", files=9)["size"], "L")
        self.assertEqual(labelled["size"], "L")
        self.assertTrue(labelled["needs_vision"])
        self.assertEqual(set(labelled), {"task_kind", "size", "risk", "needs_vision", "needs_long_context"})
        self.assertTrue(classify("a long context page", lines=801)["needs_long_context"])
        self.assertEqual(classify("touch the migration", said={"risk": "low"})["risk"], "high")
        for kind in ("work_order", "research", "loop", "night", "replay", "picture", "escalation"):
            routed = route_job(kind, _cell())
            self.assertIn("model", routed)
            self.assertNotEqual(routed["model"], chair_model("engineering"))
        self.assertEqual(route_job("picture", _cell())["rule"], "failover")
        for kind in ("decision", "plan", "review", "priority", "deploy", "inspector", "council-ceo"):
            with self.assertRaises(ValueError):
                route_job(kind, _cell())
        pinned = tune(0.40, 0.50, False)
        self.assertEqual(pinned, {"pinned": True, "explore": 5})
        self.assertEqual(tune(0.50, 0.50, True), {"pinned": False, "explore": 10})
        self.assertTrue(enabled({"router": False}))
        self.assertEqual(rate_used(9, 0.9, 0.2), 0.2)
        self.assertEqual(rate_used(10, 0.9, 0.2), 0.9)
        self.assertEqual(report_line(4, 1, 2, "glm"), "12 ROUTING 4 / 1 / 2 / glm")
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        conn.executescript(VIEW.read_text())
        columns = [row[1] for row in conn.execute("PRAGMA table_info(routes)")]
        self.assertEqual(columns, ["task_kind", "size", "risk", "model", "n", "passed_first_time", "median_seconds", "cost_per_task", "source", "last_updated"])
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO routes (task_kind, size, risk, model, n, passed_first_time, source)"
                " VALUES ('page', 'S', 'low', 'glm-5.4', 1, 2, 'live')"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO routes (task_kind, size, risk, model, n, passed_first_time, source)"
                " VALUES ('page', 'XL', 'low', 'glm-5.4', 1, 1, 'live')"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO route_log (id, decided_at, candidates_json, picked, rule, outcome)"
                " VALUES ('bad', ?, '[]', 'glm-5.4', 'bar', 'nope')",
                (NOW,),
            )
        label = json.dumps(classify("build a page"))
        override = json.dumps({"risk": "high"})
        insert_labelled(conn, "r1", "e1", NOW, label, override, "[]", "glm-5.4", "bar", 1)
        stored = conn.execute("SELECT label_json, overrides_json, decided_at FROM route_log WHERE id = 'r1'").fetchone()
        self.assertIn("page", stored[0])
        self.assertIn("high", stored[1])
        finish_route(conn, "r1", "pass_first", 3, 1)
        self.assertEqual(conn.execute("SELECT outcome, seconds, cost FROM route_log WHERE id = 'r1'").fetchone(), ("pass_first", 3, 1))
        before = conn.execute("SELECT COUNT(*) FROM routes").fetchone()[0]
        move_level(1, 0)
        self.assertEqual(on_top_fail(0), "andy")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM routes").fetchone()[0], before)
        for index in range(10):
            conn.execute(
                "INSERT INTO route_log (id, decided_at, candidates_json, picked, rule, outcome, cost)"
                " VALUES (?, ?, '[]', 'glm-5.4', 'failover', 'pass_first', 1)",
                (f"live{index}", NOW, ),
            )
        conn.execute(
            "INSERT INTO routes (task_kind, size, risk, model, n, passed_first_time, source)"
            " VALUES ('page', 'S', 'low', 'glm-5.4', 1, 0, 'live')"
        )
        conn.execute(
            "INSERT INTO routes (task_kind, size, risk, model, n, passed_first_time, source)"
            " VALUES ('page', 'S', 'low', 'glm-5.4', 3, 1, 'bakeoff')"
        )
        self.assertEqual(apply_live(conn), 1)
        live_n = conn.execute("SELECT n FROM routes WHERE source = 'live'").fetchone()[0]
        bake_n = conn.execute("SELECT n FROM routes WHERE source = 'bakeoff'").fetchone()[0]
        self.assertEqual(live_n, 11)
        self.assertEqual(bake_n, 3)
        shown = panel(conn)
        self.assertEqual(set(shown), {"picks", "pass_rate", "escalations", "local"})
        self.assertGreater(shown["local"], 0)
        compared = rows(conn)
        self.assertTrue(all("cost" in row and "passed_first" in row for row in compared))
        conn.close()
        with tempfile.TemporaryDirectory() as raw:
            tracked = connect(Path(raw))
            with self.assertRaises(ValueError):
                change_setting(tracked, "control/models.json")
            tracked.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at)"
                " VALUES ('case-route', 'born', 'office', 'evals/route.yaml', 'abc', ?)",
                (NOW,),
            )
            tracked.execute(
                "INSERT INTO improvements (id, kind, target_path, diff_path, case_id, proposer, status)"
                " VALUES ('imp-route', 'model_route', 'control/models.json', 'control/diffs/route.diff', 'case-route', 'office', 'proposed')"
            )
            change_setting(tracked, "control/models.json")
            tracked.close()


if __name__ == "__main__":
    unittest.main()
