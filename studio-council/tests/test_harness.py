import json
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.bot_route import COUNCILS
from orchestrator.council_checks import CHECKS
from orchestrator.harness import (
    accept_harness_change, allow_instrument, code_can_pass, council_names, guard_write, load_all,
    load_plugin, on_fail, prepare_brief, proof_ready, require_base, reviewer_ok, screen_reply,
    should_run, stuck, tick_item,
)

ROOT = Path(__file__).resolve().parents[1]


class HarnessTest(unittest.TestCase):
    def test_thirteen_plugins_load_and_the_daemon_does_not_name_them(self):
        self.assertEqual(council_names(), list(COUNCILS))
        plugins = load_all()
        self.assertEqual(set(plugins), set(COUNCILS))
        for name in ("ceo", "office", "product", "engineering", "qa-release", "ai-council", "growth", "legal-safety", "ops-support"):
            self.assertEqual(plugins[name]["id"], name)
            for check in plugins[name]["checks"]:
                self.assertIn(check["id"], CHECKS)
                self.assertTrue((ROOT / "checks" / f"{check['id']}.py").is_file())
        daemon = (ROOT / "orchestrator" / "studio_daemon.py").read_text()
        for name in COUNCILS:
            self.assertNotIn(f'"{name}"', daemon)
            self.assertNotIn(f"'{name}'", daemon)
        for plugin in plugins.values():
            for check in plugin["checks"]:
                script = ROOT / "checks" / f"{check['id']}.py"
                self.assertTrue(script.is_file(), check["command"])
                self.assertIn(check["id"], check["command"])
                self.assertTrue(check["blind_spot"])
                self.assertTrue(check["covered_by"])
        sample = plugins["ceo"]
        brief = prepare_brief(sample, "Build the studio", "Be accurate")
        self.assertEqual(brief["context"][:5], ["owner card", "conduct card", "situation view", "item brief", "fresh context"])
        self.assertEqual(brief["context"][5:], sample["context"])
        require_base(brief)
        with self.assertRaises(ValueError):
            require_base({"context": ["wheel"]})
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            with self.assertRaises(ValueError):
                accept_harness_change(conn, "control/harness/ceo.json")
            conn.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at)"
                " VALUES ('case1', 'born', 'office', 'evals/cases/proposed/case1.yaml', 'abc', '2026-12-18 12:00:00')"
            )
            conn.execute(
                "INSERT INTO improvements (id, kind, target_path, diff_path, case_id, proposer, status)"
                " VALUES ('imp1', 'prompt', 'control/harness/ceo.json', 'control/diffs/imp1.diff', 'case1', 'office', 'proposed')"
            )
            accept_harness_change(conn, "control/harness/ceo.json")
            conn.close()
        tick_item("proof-1", "eng-exec", "qa-release", "pass")
        with self.assertRaises(ValueError):
            tick_item(None, "eng-exec", "qa-release", "pass")
        screened = screen_reply(
            raw='{"goal": "ship", "steps": ["gate"]}',
            schema={"type": "object", "required": ["goal", "steps"], "properties": {}},
            owner_words="ship the gate", answered=[], failures=0, matches=[], looked="the catalog",
            diff_files=["a.py"], allowed_files=["a.py", "b.py"],
        )
        self.assertTrue(screened["ok"])
        self.assertTrue(screened["gate"])
        self.assertTrue(screened["diff"])
        self.assertTrue(screened["conduct"])
        broken = screen_reply(
            raw="not json",
            schema={"type": "object", "required": ["goal"], "properties": {}},
            owner_words="ship", answered=[], failures=0, matches=[], looked="the catalog",
            diff_files=["c.py"], allowed_files=["a.py"],
        )
        self.assertFalse(broken["ok"])
        self.assertIsNotNone(broken["schema"])
        self.assertFalse(broken["diff"])
        self.assertEqual(brief["role_cards"], sample["role_cards"])
        self.assertFalse(allow_instrument("ceo", "planner", sample))
        self.assertTrue(proof_ready(sample, ["decision", "promise", "handoff"]))
        self.assertFalse(proof_ready(sample, ["decision"]))
        self.assertTrue(stuck(["same instruction", "same instruction"], "same instruction"))
        self.assertFalse(should_run(sample["checks"][0], "review", ["ceo"], "ceo"))
        self.assertTrue(should_run(sample["checks"][0], "plan", ["ceo"], "ceo"))
        self.assertEqual(on_fail(1), "return")
        self.assertEqual(on_fail(2), "andy")
        self.assertFalse(code_can_pass("taste"))
        self.assertTrue(reviewer_ok("deepseek-v4.1-flash:1214", "kimi-k3.1-pro", "reviewer"))
        self.assertFalse(reviewer_ok("glm-5.4", "glm-5.4", "reviewer"))
        self.assertFalse(reviewer_ok("kimi-k3.1-pro", "glm-5.4", "team"))
        with self.assertRaises(PermissionError):
            guard_write("qa-exec", ROOT / "control" / "harness" / "ceo.json", ROOT / "checks")
        broken = json.loads((ROOT / "control" / "harness" / "ceo.json").read_text())
        broken.pop("done")
        path = ROOT / "control" / "harness" / "ceo.json"
        copy = path.read_text()
        try:
            path.write_text(json.dumps(broken))
            with self.assertRaises(ValueError):
                load_plugin(path)
        finally:
            path.write_text(copy)


if __name__ == "__main__":
    unittest.main()
