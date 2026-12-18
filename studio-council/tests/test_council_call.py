import json
import unittest
from pathlib import Path

from orchestrator.council.stage_prompt import stage_prompt, task_sits
from orchestrator.council_call import schema_order, take_reply

SCHEMA = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "schemas", "plan.schema.json").read_text())


class CouncilCallTest(unittest.TestCase):
    def test_a_bad_reply_is_reasked_once_and_the_schema_order_is_fixed(self):
        self.assertEqual(schema_order("lens.schema.json"), ["claims", "evidence", "position"])
        self.assertEqual(schema_order("chairman.schema.json"), ["ruling", "reasons"])
        self.assertEqual(task_sits(None), "after")
        self.assertEqual(task_sits("task-first"), "before")
        text = stage_prompt(
            "A", "1", council="design", owner_card="Build the studio (L-1)", material="change the gate",
            task="Review the gate.", schema='{"position": "string"}', example='{"position": "hold"}',
            model="task-first",
        )
        self.assertLess(text.index("Review the gate."), text.index("change the gate"))
        asked = []

        def ask(error):
            asked.append(error)
            return "still bad"

        failed = take_reply("not json", SCHEMA, ask)
        self.assertTrue(failed["failed"])
        self.assertEqual(failed["asks"], 2)
        self.assertEqual(len(asked), 1)
        self.assertIn("Expecting value", asked[0])

        def repair(error):
            return json.dumps({"goal": "ship", "steps": ["gate"]})

        fixed = take_reply("{", SCHEMA, repair)
        self.assertTrue(fixed["ok"])
        self.assertEqual(fixed["asks"], 2)
        self.assertEqual(fixed["value"]["goal"], "ship")


if __name__ == "__main__":
    unittest.main()
