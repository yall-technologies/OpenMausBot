import unittest

from orchestrator.reply_gate import check, resolve


class ReplyGateTest(unittest.TestCase):
    def test_eight_fixtures(self):
        one = resolve("fix that thing from earlier", ["export"], "tracker")
        self.assertEqual(one["cites"], ["export"])
        self.assertIsNone(one["question"])
        two = resolve("fix that thing from earlier", ["export", "invoice"], "tracker")
        self.assertEqual(two["question"], ["export", "invoice"])
        none = resolve("fix that thing from earlier", [], "tracker")
        self.assertIn("tracker", none["text"])
        self.assertIsNotNone(none["question"])
        made_up = check("as we discussed, the export is done", "", [], 0, [], "tracker")
        self.assertEqual(made_up["reason"], "made-up")
        echo = check("please make the export", "please make the export", [], 0, ["export"], "tracker")
        self.assertEqual(echo["reason"], "echo")
        unsure = check("I'm not sure", "", [], 0, [], "tracker")
        self.assertEqual(unsure["reason"], "bare-doubt")
        asked = check("Is the price monthly?", "", ["is the price monthly?"], 0, [], "tracker")
        self.assertEqual(asked["reason"], "already-answered")
        again = check("still wrong", "", [], 2, ["export", "invoice"], "tracker")
        self.assertEqual(again["fallback"], "Do you mean export or invoice?")


if __name__ == "__main__":
    unittest.main()
