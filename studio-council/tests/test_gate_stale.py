import unittest

from orchestrator.stale_gate import judge

LEDGER = [
    {"id": "old", "topic": "models.order", "statement": "local first", "quote": "local first", "valid_to": "2026-12-18T00:00:00"},
    {"id": "new", "topic": "models.order", "statement": "cloud first", "quote": "cloud models first", "valid_to": None},
]


class GateStaleTest(unittest.TestCase):
    def test_phantom_reask_stale_contradiction_and_the_split(self):
        phantom = judge(
            "it's looking for those step names now",
            ledger=LEDGER, actions=[], open_questions=[], bound=None, thread=[],
        )
        self.assertFalse(phantom["ok"])
        self.assertEqual(phantom["reason"], "phantom_action")
        reasked = judge(
            "could you say that in your own words?",
            ledger=LEDGER, actions=[], open_questions=[{"id": "q1"}], bound="Yeah, that's fine", thread=[],
        )
        self.assertEqual(reasked["reason"], "re_ask")
        self.assertTrue(reasked["work_started"])
        stale = judge(
            "as old said, local first",
            ledger=LEDGER, actions=[], open_questions=[], bound=None, thread=[],
        )
        self.assertEqual(stale["reason"], "stale")
        self.assertEqual(stale["id"], "old")
        clash = judge(
            "local models come first",
            ledger=LEDGER, actions=[], open_questions=[], bound=None, thread=[],
        )
        self.assertEqual(clash["reason"], "contradiction")
        self.assertEqual(clash["id"], "new")
        self.assertEqual(clash["quote"], "cloud models first")
        argued = judge(
            "I argue new is wrong: cloud first is not the whole order",
            ledger=LEDGER, actions=[], open_questions=[], bound=None, thread=[],
        )
        self.assertTrue(argued["ok"])
        self.assertEqual(argued["reason"], "pushback")
        split = judge(
            "here is the rest",
            ledger=LEDGER, actions=[], open_questions=[], bound=None, thread=["yes", "I haven't seen it"],
        )
        self.assertEqual(split["reason"], "split")


if __name__ == "__main__":
    unittest.main()
