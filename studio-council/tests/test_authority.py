import unittest
from pathlib import Path

from orchestrator.authority import (
    RULES, RuleBreak, accept_milestone, agent_action, cannot_build, council_answer,
    cut_for_date, ending, export_bundle, file_length, forecast, hands_write, keep_complaint,
    key_text, ladder, legal_gate, lesson, mark_done, mark_verified, objection, owner_contact,
    question_card, rank_sources, ready, record_spend, reply, resolve_workspace, scoreboard,
    sessions, setup_ask, signatures, skip_test, step_contract, stop_release, who_decides,
)

ROOT = Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "control" / "standard_v2_upgrades.md"


class AuthorityTest(unittest.TestCase):
    def test_the_addendum_names_u1_through_u14(self):
        text = ADDENDUM.read_text()
        self.assertLessEqual(len(text.splitlines()), 300)
        for number in range(1, 15):
            self.assertIn(f"U-{number} ", text)
            self.assertIn(f"test_u{number}_", text)

    def test_order_contact_council_and_one_workspace(self):
        self.assertEqual(rank_sources(["studio_prd", "owner_rulebook"]), ("owner_rulebook", "studio_prd"))
        self.assertEqual(owner_contact("deploy approval", escalations_left=0), "owner")
        with self.assertRaises(RuleBreak):
            owner_contact("status", escalations_left=0)
        self.assertEqual(owner_contact("question", escalations_left=0, business=True, default="cloud"), "default")
        self.assertEqual(who_decides("rename the gate"), "andy")
        self.assertEqual(who_decides("price"), "business")
        council_answer(["deepseek-v4.1-flash:1214", "kimi-k3.1-pro", "minimax-m3.1-flash", "glm-5.4"])
        with self.assertRaises(RuleBreak):
            council_answer(["glm-5.4"])
        self.assertEqual(resolve_workspace({"gate": "row-1"}, "gate"), "row-1")
        self.assertIsNone(resolve_workspace({}, "gate"))

    def test_hands_keys_done_and_stops(self):
        root = Path("/tmp/worktree-authority")
        root.mkdir(exist_ok=True)
        hands_write(root / "file.py", root)
        with self.assertRaises(RuleBreak):
            hands_write(Path("/tmp/outside-authority.py"), root)
        with self.assertRaises(RuleBreak):
            agent_action("deploy", approved=False)
        agent_action("deploy", approved=True)
        with self.assertRaises(RuleBreak):
            key_text("api_key=abc")
        accept_milestone([True, True, True], "eng-exec", "qa-release", "pass")
        with self.assertRaises(RuleBreak):
            accept_milestone([True, True], "eng-exec", "qa-release", "pass")
        mark_done(10)
        with self.assertRaises(RuleBreak):
            mark_done(9)
        mark_verified("inspector")
        with self.assertRaises(RuleBreak):
            mark_verified("engineering")
        self.assertEqual(stop_release("Release"), "stop")
        with self.assertRaises(RuleBreak):
            legal_gate()
        self.assertFalse(record_spend(12)["blocked"])
        with self.assertRaises(RuleBreak):
            skip_test("delete")
        file_length(300)
        with self.assertRaises(RuleBreak):
            file_length(301)
        with self.assertRaises(RuleBreak):
            cut_for_date("step")
        sessions(3, [True, False, False])
        with self.assertRaises(RuleBreak):
            sessions(4, [True])
        with self.assertRaises(RuleBreak):
            ending("I don't know")
        asked = set()
        setup_ask(asked, "dns")
        with self.assertRaises(RuleBreak):
            setup_ask(asked, "dns")
        self.assertNotIn(15, RULES)
        self.assertNotIn(16, RULES)
        keep_complaint("say it again", "say it again")
        with self.assertRaises(RuleBreak):
            reply(False, None, ["a"])
        self.assertEqual(reply(True, None, ["the gate", "the page"]), "Do you mean the gate or the page?")

    def test_u1_missing_signature_blocks(self):
        with self.assertRaises(RuleBreak):
            signatures(["design", "qa-release"], {"design": "not my area"})

    def test_u2_objection_needs_a_check(self):
        objection("tests/test_gate.py")
        with self.assertRaises(RuleBreak):
            objection(None)

    def test_u3_plan_b_before_cannot_build(self):
        cannot_build(True, True)
        with self.assertRaises(RuleBreak):
            cannot_build(True, False)

    def test_u4_andy_logs_technical_changes(self):
        self.assertEqual(who_decides("split the file"), "andy")

    def test_u5_step_contract(self):
        step_contract({"enters": "brief", "leaves": "work order", "check": "schema"})
        with self.assertRaises(RuleBreak):
            step_contract({"enters": "brief"})

    def test_u6_failure_ladder(self):
        ladder(["fixer", "rerun", "andy"])
        with self.assertRaises(RuleBreak):
            ladder(["andy", "fixer"])

    def test_u7_ready_bar(self):
        ready(3, "catalog", "qa-release", "2 days")
        with self.assertRaises(RuleBreak):
            ready(2, "catalog", "qa-release", "2 days")

    def test_u8_failure_becomes_a_step(self):
        self.assertEqual(lesson(["open"], "the gate"), ["open", "the gate"])

    def test_u9_forecast_stays_an_estimate(self):
        self.assertEqual(forecast(4), "estimate")
        self.assertEqual(forecast(5), "measured")

    def test_u10_one_card_and_no_repeat(self):
        question_card([{"default": "cloud"}])
        with self.assertRaises(RuleBreak):
            question_card([{"default": ""}] * 6)

    def test_u11_line_cap(self):
        with self.assertRaises(RuleBreak):
            file_length(400)

    def test_u12_guards_rerun(self):
        from orchestrator.guards import prove
        self.assertEqual(len(prove()), 4)

    def test_u13_export_bundle(self):
        self.assertEqual(export_bundle(["owner.md"]), ["owner.md"])

    def test_u14_scoreboard(self):
        scoreboard({"first_try": 1, "objections_true": 1, "andy_calls": 1, "cycle_time": 1, "escapes": 0})
        with self.assertRaises(RuleBreak):
            scoreboard({"first_try": 1})


if __name__ == "__main__":
    unittest.main()
