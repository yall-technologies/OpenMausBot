"""Pin the omb verbs the daemon is allowed to call."""

import unittest
from pathlib import Path

from orchestrator.transport import (
    apply_argv, doctor_argv, events_argv, interrupt_argv, pause_argv, resume_argv, run_argv, status_argv,
)

ROOT = Path(__file__).resolve().parents[2]


class OmbCliTest(unittest.TestCase):
    def test_verbs_match_the_shipped_command_line(self):
        program = ROOT / "bin" / "omb"
        event = {"id": "e1", "workspace": "app", "milestone": "m", "kind": "turn"}
        run = run_argv(program, "ceo", "msg.txt", event)
        self.assertEqual(run[1], "run")
        self.assertIn("--send-id", run)
        self.assertIn("--wait", run)
        self.assertIn("job", run)
        self.assertIn("--timeout", run)
        self.assertIn("45m", run)
        self.assertEqual(events_argv(program)[1:], ["events", "--kind", "message"])
        self.assertEqual(pause_argv(program)[1:], ["bots", "pause", "--all"])
        self.assertEqual(resume_argv(program)[1:], ["bots", "resume", "--all"])
        self.assertEqual(interrupt_argv(program, "t1")[1:], ["interrupt", "--thread", "t1", "--tree"])
        self.assertIn("--check", apply_argv(program, "control/studio-team.yaml", check=True))
        self.assertEqual(doctor_argv(program)[1:], ["doctor", "--json"])
        self.assertEqual(status_argv(program)[1:], ["status", "--json"])


if __name__ == "__main__":
    unittest.main()
