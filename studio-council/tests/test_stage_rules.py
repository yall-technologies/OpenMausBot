import unittest

from orchestrator.stage_rules import FORBIDDEN, LENS, POINT, blind_packet, call_count, stage_prompt, verdict


class StageRulesTest(unittest.TestCase):
    def test_owner_stage_rules_hold_for_a_thousand_turns(self):
        for _ in range(1000):
            result = verdict(
                {"A": "keep", "B": "other", "C": "other"},
                {"A": "keep", "B": "other", "C": "other"},
                [{"point": "stop the export", "refuted": False, "seat": "C"}],
            )
            self.assertIn("stop the export", result["putt"])
            self.assertEqual(result["stages"], ["0", "1", "2", "3", "4"])
        dropped = verdict(
            {"A": "old"},
            {"A": "old"},
            [{"point": "false alarm", "check_passed": True, "refuted": False, "seat": "B"}],
        )
        self.assertNotIn("false alarm", dropped["kept"])
        kept_first = verdict(
            {"A": "right"},
            {"A": "gave-up"},
            [{"right_first": True, "first": "right", "seat": "A", "refuted": True}],
        )
        self.assertEqual(kept_first["putt"], "right")
        lone = verdict(
            {"A": "majority", "C": "evidence"},
            {"A": "majority", "C": "evidence"},
            [{"point": "evidence", "lone_evidence": True, "refuted": False, "seat": "C"}],
        )
        self.assertEqual(lone["putt"], "evidence")
        flagged = verdict({"A": "earlier"}, {"A": "later"}, [{"seat": "B", "point": "x", "refuted": True}])
        self.assertIn("A", flagged["flagged"])
        self.assertEqual(flagged["putt"], "earlier")
        self.assertEqual(call_count(False, False), 8)
        self.assertEqual(call_count(False, True), 11)
        packet = blind_packet({"A": "one", "B": "two", "C": "three"})
        self.assertEqual(set(packet["A"]), {"X", "Y"})
        for seat in LENS:
            text = stage_prompt(seat, "1").lower()
            self.assertIn(LENS[seat].split()[0].lower(), text)
            self.assertIn(POINT.split()[0].lower(), text)
            for word in FORBIDDEN:
                self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
