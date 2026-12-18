import unittest

from orchestrator.not_found import SOURCES, judge, places


class NotFoundTest(unittest.TestCase):
    def test_a_claimed_miss_needs_every_source_and_an_empty_drive(self):
        self.assertEqual(set(SOURCES), {"document", "decision", "file", "person", "past message"})
        self.assertEqual(places("document"), ["chat", "ledger", "memory", "repo", "drive"])
        reply = "there's no Hormozi material in your Drive"
        hidden = judge(
            reply, kind="document", subject="Hormozi", searched=["chat", "ledger"],
            folders=["Hormozi"], ledger=["The Hormozi notes are in Drive"],
        )
        self.assertFalse(hidden["ok"])
        self.assertEqual(hidden["reason"], "not_found_unproven")
        missed = judge(
            "I looked and found nothing on mars shoes",
            kind="document", subject="mars shoes",
            searched=["chat", "ledger", "memory", "repo", "drive"],
            folders=[], ledger=[],
        )
        self.assertTrue(missed["ok"])
        self.assertEqual(missed["searched"], places("document"))
        partial = judge(
            "I looked and found nothing on mars shoes",
            kind="document", subject="mars shoes",
            searched=["chat", "ledger"], folders=[], ledger=[],
        )
        self.assertFalse(partial["ok"])


if __name__ == "__main__":
    unittest.main()
