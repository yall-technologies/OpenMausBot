import unittest

from orchestrator.forecast_gate import line
from orchestrator.self_watch import drift_status, one_loop


class SelfWatchTest(unittest.TestCase):
    def test_one_loop_reports_an_extra_tool_and_stops_a_repeat(self):
        team = {"eng-exec": ["read", "test"]}
        live = {"eng-exec": ["read", "test", "shell"]}
        result = one_loop(team, live, {"eng-exec": 20})
        self.assertEqual(result["reports"], ["eng-exec has extra tool shell"])
        self.assertEqual(result["actions"]["eng-exec"], "stop")
        quiet = one_loop(team, {"eng-exec": ["read"]}, {"eng-exec": 1})
        self.assertEqual(quiet["reports"], [])
        self.assertEqual(quiet["actions"]["eng-exec"], "run")
        self.assertEqual(drift_status(6), "drift")
        self.assertEqual(drift_status(0), "clean")
        self.assertEqual(line(False), "forecast: not yet measured")
        self.assertEqual(line(True), "forecast: measured")


if __name__ == "__main__":
    unittest.main()
