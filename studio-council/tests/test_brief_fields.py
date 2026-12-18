"""Each brief field rule refuses through the compile endpoint."""

import unittest

from orchestrator.brief_examples import ENGINEERING, OWNER_B46
from tests.live_http import Running


def brief(**changes):
    row = dict(ENGINEERING)
    row.update(changes)
    return {
        "owner_text": OWNER_B46,
        "milestone": "m-fields",
        "worktree": "demo",
        "briefs": [row],
    }


class BriefFieldTest(unittest.TestCase):
    def setUp(self):
        self.api = Running()

    def tearDown(self):
        self.api.close()

    def refuse(self, changes, needle):
        status, body = self.api.post("/v1/briefs", brief(**changes))
        self.assertEqual(status, 422, body)
        self.assertIn(needle, body["error"])

    def test_role_goal_why_and_empty_rules(self):
        self.refuse({"role": "stranger"}, "16")
        self.refuse({"goal": "Ship the stock list and also the billing page."}, "goal")
        self.refuse({"why": OWNER_B46}, "why")
        self.refuse({"constraints": "   "}, "constraints")
        self.refuse({"out_of_scope": "   "}, "out_of_scope")
        self.refuse({"output_format": "not-a-schema"}, "output_format")
        self.refuse({"acceptance": ["One check that is long enough."]}, "acceptance")
        self.refuse({
            "questions": [{"text": "What column type should the reorder field use?", "ask_whom": "owner", "default": "numeric"}],
        }, "business")
        self.refuse({"expert_frame": "One.\nTwo.\nThree.\nFour."}, "expert_frame")
        status, body = self.api.post("/v1/briefs", brief())
        self.assertEqual(status, 200, body)


if __name__ == "__main__":
    unittest.main()
