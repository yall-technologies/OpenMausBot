import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.governor import admit, batch_local, screenshot, unload_lenses
from orchestrator.item_circle import ask, build_ready, decide, review, sign_audit, start_build, write_plan
from orchestrator.stage_reply import pushback, revise, settle, stage0
from orchestrator.turn_bounds import inspect, lane_forecast, max_plan, run_rounds

NOW = "2026-12-18T12:00:00"


def _plan():
    return {
        "changes": ["the gate"],
        "ripple": ["a shared piece"],
        "reuse": "searched",
        "forecast": "one lane",
        "cannot_undo": ["schema"],
        "auditor": "qa-release",
        "milestones": [{
            "title": "gate",
            "plan_b": "leave the gate",
            "tests": [
                {"name": "red", "seen_red": True},
                {"name": "green", "seen_red": True},
                {"name": "hold", "seen_red": True},
            ],
        }],
    }


class ItemCircleTest(unittest.TestCase):
    def test_the_circle_and_the_turn_bounds(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            conn = connect(root)
            insert_workspace(conn, "app1", "App", "One", str(root / "app"), "app/app1", NOW)
            row = ask(conn, "ship the gate", "msg-1", "app1")
            stored = conn.execute("SELECT source_message_ids, status FROM inbox_items WHERE id = ?", (row,)).fetchone()
            self.assertEqual(stored[0], "msg-1")
            self.assertEqual(conn.execute("SELECT state FROM workspaces WHERE slug = 'app1'").fetchone()[0], "Not started")
            path = root / "plan.json"
            write_plan(path, _plan())
            broken = _plan()
            broken["milestones"][0]["tests"][0]["seen_red"] = False
            with self.assertRaises(ValueError):
                write_plan(root / "bad.json", broken)
            decide(conn, "ship the gate", ["design", "engineering"], {
                "design": {"yes": "keep it", "no": "a second screen"},
                "engineering": {"yes": "one file", "no": "a new service"},
            }, "a shared piece reaches both", NOW)
            build_ready(conn, "ship the gate", ["design", "engineering"])
            with self.assertRaises(ValueError):
                build_ready(conn, "ship the gate", ["design", "engineering", "money"])
            home = root / "app"
            home.mkdir()
            target = home / "gate.py"
            target.write_text("gate\n")
            self.assertEqual(start_build("app/app1", home, target, jailed=True)["branch"], "app/app1")
            with self.assertRaises(ValueError):
                start_build("main", home, target, jailed=True)
            with self.assertRaises(PermissionError):
                start_build("app/app1", home, target, jailed=False)
            with self.assertRaises(ValueError):
                start_build("app/app1", home, root / "outside.py", jailed=True)
            conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('ms1', 'app1', 1, 'gate')")
            conn.execute(
                "INSERT INTO checks (id, milestone, kind, raised_by, claim, command, last_result) VALUES ('c1', 'ms1', 'objection', 'qa-release', 'the gate holds', 'pytest', 'pass')"
            )
            review(conn, "app1", "ms1", "qa-release", "engineering", "pass", "the proof is the test", NOW)
            with self.assertRaises(ValueError):
                review(conn, "app1", "ms1", "engineering", "engineering", "pass", "same hands", NOW)
            signed = sign_audit(conn, "ms1", "inspector", "the test exited 0", NOW)
            self.assertTrue(signed)
            with self.assertRaises(PermissionError):
                sign_audit(conn, "ms1", "engineering", "the test exited 0", NOW)
            conn.execute("INSERT INTO incidents (id) VALUES ('open-1')")
            with self.assertRaises(ValueError):
                review(conn, "app1", "ms1", "qa-release", "engineering", "pass", "blocked", NOW)
            digest = stage0(conn, "turn-1", "the brief and the pack", ["secret-value"])
            saved = conn.execute("SELECT model, output, stage FROM turn_stages WHERE turn_id = 'turn-1'").fetchone()
            self.assertEqual(saved[0], "qwen3-8b")
            self.assertEqual(saved[1], digest)
            self.assertEqual(saved[2], 0)
            with self.assertRaises(PermissionError):
                stage0(conn, "turn-2", "secret-value is here", ["secret-value"])
            conn.close()
        calls = []
        self.assertEqual(len(run_rounds(lambda number: calls.append(number) or number, 9)), 3)
        self.assertEqual(calls, [1, 2, 3])
        four = [
            {"verdict": "pass"},
            {"verdict": "fail"},
            {"verdict": "pass"},
            {"verdict": "pass"},
        ]
        self.assertEqual(inspect(four), "fail")
        with self.assertRaises(ValueError):
            inspect(four[:3])
        self.assertIsNone(max_plan([{"factor": "waiting line", "wait": "4m"}, {"factor": "other", "wait": "1m"}]))
        card = max_plan([
            {"factor": "waiting line", "wait": "4m"},
            {"factor": "waiting line", "wait": "6m"},
            {"factor": "waiting line", "wait": "9m"},
        ])
        self.assertEqual(card, {"card": "Max plan", "wait": "9m"})
        one = lane_forecast(6000, 1)
        two = lane_forecast(6000, 2)
        self.assertNotEqual(one["days"], two["days"])
        self.assertIn("lanes", one["limit"])
        loaded = {"qwen3-8b": 8, "lens-a": 40, "lens-b": 40}
        waited = admit(loaded, "chair", 30, 100, ["lens-a", "lens-b"], set(), 0)
        self.assertTrue(waited["wait"])
        fitted = admit(loaded, "chair", 30, 100, ["lens-a", "lens-b"], {"lens-b"}, 2)
        self.assertEqual(fitted["unloaded"], "lens-a")
        self.assertIn("qwen3-8b", fitted["loaded"])
        self.assertIn("lens-b", fitted["loaded"])
        stages = {"1": "kept", "2": "kept"}
        dropped = unload_lenses(["a", "b", "c"], stages)
        self.assertEqual(dropped["lenses"], ["c"])
        self.assertEqual(dropped["stages"], stages)
        order = batch_local(["t1", "t2"], "owner-reply")
        self.assertEqual(order[0], ("owner", "owner-reply"))
        self.assertEqual(order[-1], ("chair", "once"))
        self.assertEqual(sum(1 for step in order if step[0] == "chair"), 1)
        held = {"name": None}

        def load(name):
            held["name"] = name

        def unload(name):
            self.assertEqual(held["name"], name)
            held["name"] = None

        self.assertEqual(screenshot(load, unload), "ornith-1.5-122b")
        self.assertIsNone(held["name"])
        revised = revise({"keep": "same", "fix": "old"}, ["fix"])
        self.assertEqual(revised["keep"], "same")
        self.assertEqual(revised["fix"], "old answered")
        answer = pushback(True, "One living document per subject.")
        self.assertTrue(answer["no"])
        self.assertIn("why", answer)
        self.assertIn("One living document", answer["why"])
        self.assertIn("smaller change", answer["putt"])
        self.assertEqual(settle(lambda: "fail")["settled_by"], "check")
        self.assertEqual(settle(lambda: "fail")["result"], "fail")


if __name__ == "__main__":
    unittest.main()
