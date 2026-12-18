"""Fixed-seed planner math for the six-task fixture."""

import json
import unittest
from pathlib import Path

from orchestrator.planner.backward import on_time
from orchestrator.planner.critical_path import critical_path
from orchestrator.planner.estimate import estimate
from orchestrator.planner.options import options_for
from orchestrator.planner.simulate import finish_times, summarize

GOLDEN = json.loads((Path(__file__).parent / "golden_six.json").read_text())
TASKS = [
    {"id": "A", "p50": 10, "p90": 20, "deps": []},
    {"id": "B", "p50": 10, "p90": 20, "deps": ["A"]},
    {"id": "C", "p50": 10, "p90": 20, "deps": ["B"]},
    {"id": "D", "p50": 5, "p90": 8, "deps": []},
    {"id": "E", "p50": 5, "p90": 8, "deps": ["D"]},
    {"id": "F", "p50": 30, "p90": 50, "deps": ["C"]},
]


class PlannerMathTest(unittest.TestCase):
    def test_percentiles_path_and_options(self):
        samples = finish_times(TASKS, 1000, 0, 1)
        summary = summarize(samples)
        self.assertEqual(summary["p50"], GOLDEN["p50"])
        self.assertEqual(summary["p80"], GOLDEN["p80"])
        self.assertEqual(summary["p90"], GOLDEN["p90"])
        self.assertEqual(critical_path(TASKS), GOLDEN["critical_path"])
        by_id = {task["id"]: task["p50"] for task in TASKS}
        self.assertEqual(sum(by_id[name] for name in GOLDEN["critical_path"]), 60)
        self.assertEqual(estimate("screen", {"screen": {"p50_min": 60, "p90_min": 120}}), (60.0, 120.0))
        deadline = GOLDEN["deadline_before_p50"]
        self.assertLess(deadline, summary["p50"])
        probability = on_time(samples, deadline)
        self.assertLess(probability, 0.5)
        choices = options_for(TASKS, samples, deadline, 0, 1)
        self.assertGreaterEqual(len(choices), 2)
        for choice in choices:
            self.assertGreater(choice["on_time_probability"], probability)


if __name__ == "__main__":
    unittest.main()
