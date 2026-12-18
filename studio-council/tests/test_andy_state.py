import unittest

from orchestrator.andy_state import accept_result, build_state
from orchestrator.conduct import card


class AndyStateTest(unittest.TestCase):
    def test_state_comes_from_rows_and_a_pasted_diff_is_refused(self):
        text = build_state({
            "owner_card": "Build the studio (L-1)",
            "open_items": [{"id": "i1", "owner": "engineering", "status": "open"}],
            "blocked": "none",
            "handoff": "qa has the diff",
            "next_decision": "merge or heal",
        })
        self.assertLessEqual(len(text.split()), 1500)
        self.assertIn("i1 engineering open", text)
        self.assertIn(card().splitlines()[0], text)
        with self.assertRaises(ValueError):
            accept_result({"outcome": "pass", "changed": "word " * 301, "proof_ids": ["p"]})
        with self.assertRaises(ValueError) as refused:
            accept_result({"outcome": "pass", "changed": "diff --git a/x b/x\n", "proof_ids": ["p"]})
        self.assertIn("references", str(refused.exception))
        kept = accept_result({"outcome": "pass", "changed": "renamed the gate", "proof_ids": ["p"], "learned": ["one"], "open": ""})
        self.assertEqual(kept["outcome"], "pass")


if __name__ == "__main__":
    unittest.main()
