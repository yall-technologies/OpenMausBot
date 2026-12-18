"""A work order or a green gate that repeats a known defect is refused."""

import tempfile
import unittest
from pathlib import Path

from orchestrator.brakes import fresh, on_result
from orchestrator.brief_check import BriefError, check_brief
from orchestrator.brief_examples import ENGINEERING
from orchestrator.paths import ROOT
from orchestrator.work_order import OrderError, check_order
from tests.live_http import Running


def _brief(**changes):
    row = dict(ENGINEERING)
    row["acceptance"] = list(ENGINEERING["acceptance"])
    row.update(changes)
    return row


class GuardrailTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        (self.work / "web" / "app" / "(app)" / "barn").mkdir(parents=True)
        (self.work / "web" / "components" / "barn").mkdir(parents=True)
        self.schemas = ROOT / "control" / "schemas"

    def tearDown(self):
        self.tmp.cleanup()

    def refuse_brief(self, **changes):
        with self.assertRaises(BriefError) as caught:
            check_brief(_brief(**changes), "a short owner note", self.work, self.schemas)
        self.assertIn("guardrail:", str(caught.exception))
        return str(caught.exception)

    def test_brief_and_work_order_refuse_each_defect(self):
        self.assertIn("unfinished", self.refuse_brief(constraints="Leave a TODO stub in the handler."))
        self.assertIn("dummy check", self.refuse_brief(constraints="The only proof is checks ok."))
        self.assertIn("boilerplate", self.refuse_brief(constraints="Copy this soul into every other bot."))
        invented = "bots:\n  ceo:\n    soul: souls/ceo.md\n"
        self.assertIn("invented config schema", self.refuse_brief(constraints=invented))
        self.assertIn(
            "demo text",
            self.refuse_brief(constraints="Put 'barn supply tracker' in ui/studio.html."),
        )
        self.assertIn(
            "SQL outside",
            self.refuse_brief(constraints="Add INSERT INTO workspaces in orchestrator/foo.py."),
        )
        order = {
            "files": [{"path": "ui/studio.html", "action": "edit"}],
            "steps": [{"path": "ui/studio.html", "text": "barn supply tracker"}],
        }
        with self.assertRaises(OrderError) as caught:
            check_order(order, {"files": [{"path": "ui/studio.html"}]})
        self.assertIn("guardrail: hardcoded demo text", str(caught.exception))

    def test_gate_does_not_clear_a_dummy_pass(self):
        state = fresh()
        on_result(state, signature="gate", passed_on_rerun=True, exit_code=0, output="checks ok")
        self.assertEqual(state["action"], "guardrail")
        self.assertEqual(state["attempt"], 1)
        self.assertIn("dummy check", state["signatures"])

    def test_http_compile_refuses_a_stub_brief(self):
        api = Running()
        try:
            status, body = api.post("/v1/briefs", {
                "owner_text": "Ship the stock list for the barns.",
                "milestone": "m-guard",
                "worktree": "demo",
                "briefs": [_brief(constraints="Leave a TODO stub in the handler.")],
            })
            self.assertEqual(status, 422, body)
            self.assertIn("guardrail:", body["error"])
            status, gate = api.post("/v1/brakes", {
                "milestone": "m-guard",
                "workspace": "barn",
                "signature": "gate",
                "passed_on_rerun": True,
                "exit_code": 0,
                "output": "checks ok",
            })
            self.assertEqual(status, 200, gate)
            self.assertEqual(gate["action"], "guardrail")
            self.assertEqual(gate["attempt"], 1)
        finally:
            api.close()


if __name__ == "__main__":
    unittest.main()
