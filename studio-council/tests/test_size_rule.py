import unittest

from orchestrator.size_rule import fit_pack, split_ask, take_reply


class SizeRuleTest(unittest.TestCase):
    def test_split_continue_and_drop_lowest_rank(self):
        self.assertEqual(split_ask(4000), ["intent", "milestones", "detail"])
        self.assertEqual(split_ask(100), ["ask"])
        cut = take_reply("abcdefghij", 4, False)
        self.assertFalse(cut["complete"])
        self.assertTrue(cut["continue"])
        self.assertEqual(take_reply("abcd", 4, True)["complete"], True)
        fitted = fit_pack(
            [{"id": "low", "rank": 1, "tokens": 5}, {"id": "high", "rank": 9, "tokens": 5}],
            5,
        )
        self.assertEqual([row["id"] for row in fitted], ["high"])


if __name__ == "__main__":
    unittest.main()
