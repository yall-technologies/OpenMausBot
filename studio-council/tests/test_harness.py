import json
import unittest
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.harness import (
    allow_instrument, code_can_pass, council_names, guard_write, load_all, load_plugin,
    on_fail, prepare_brief, proof_ready, reviewer_ok, should_run, stuck,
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
        self.assertEqual(brief["context"], sample["context"])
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
