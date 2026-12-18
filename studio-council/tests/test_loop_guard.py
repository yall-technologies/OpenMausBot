import unittest

from orchestrator.loop_guard import enabled, observe


class LoopGuardTest(unittest.TestCase):
    def test_hands_are_steered_at_five_and_stopped_at_twenty(self):
        self.assertTrue(enabled("eng-exec", daemon_started=True))
        self.assertFalse(enabled("ceo", daemon_started=True))
        self.assertEqual(observe("qa-exec", 4, daemon_started=True), "run")
        self.assertEqual(observe("qa-exec", 5, daemon_started=True), "steer")
        self.assertEqual(observe("ops-exec", 20, daemon_started=True), "stop")
        self.assertEqual(observe("ceo", 20, daemon_started=True), "run")


if __name__ == "__main__":
    unittest.main()
