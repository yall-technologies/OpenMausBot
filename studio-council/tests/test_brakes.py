"""Brakes, Plan B, escalation caps, playbooks, and heal 3."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.brakes import fresh, on_result, proxy_down
from orchestrator.db.apply_sql import apply_dir
from orchestrator.db.controls_io import ensure_control
from orchestrator.db.escalation_io import insert_escalation, owner_message_count
from orchestrator.db.tx import open_db
from orchestrator.escalation import Council, EscalationError, decide
from orchestrator.http_api import prepare
from orchestrator.heal_fresh import fresh_start
from orchestrator.paths import ROOT
from orchestrator.pause_all import claim, pause
from orchestrator.plan_b import PlanError, cannot_build_allowed, require_plan_b, run_plans
from orchestrator.playbooks import close_escalation, heal_brief, load_playbooks
from orchestrator.procedure_learn import auditor_miss, brief_includes, learn, probation_flag

MIGRATIONS = ROOT / "db" / "migrations"
SEEDS = ROOT / "db" / "seeds" / "playbooks.csv"


class BrakesTest(unittest.TestCase):
    def test_same_failure_escalates_at_attempt_two(self):
        state = fresh()
        on_result(state, signature="same-test")
        self.assertFalse(state["escalated"])
        on_result(state, signature="same-test")
        self.assertTrue(state["escalated"])
        self.assertEqual(state["attempt"], 2)
        self.assertNotEqual(state["attempt"], 4)

    def test_different_failures_escalate_at_attempt_four(self):
        state = fresh()
        for name in ("a", "b", "c"):
            on_result(state, signature=name, committed=True, root_cause=name)
            self.assertFalse(state["escalated"])
        on_result(state, signature="d", committed=True, root_cause="d")
        self.assertTrue(state["escalated"])
        self.assertEqual(state["attempt"], 4)

    def test_timeout_interrupts_and_lint_or_rerun_spend_nothing(self):
        hung = fresh()
        on_result(hung, exit_code=4, minutes=45)
        self.assertTrue(hung["interrupted"])
        self.assertEqual(hung["action"], "interrupt --tree")
        self.assertEqual(hung["attempt"], 1)
        lint = fresh()
        on_result(lint, signature="lint", lint_only=True)
        self.assertEqual(lint["attempt"], 0)
        self.assertEqual(lint["action"], "fixers")
        rerun = fresh()
        on_result(rerun, signature="once", passed_on_rerun=True)
        self.assertEqual(rerun["attempt"], 0)

    def test_plan_b_and_cannot_build_rule(self):
        early = run_plans(["fail", "pass"])
        self.assertEqual(early["plan"], "A")
        self.assertEqual(early["escalations"], 0)
        moved = run_plans(["fail", "fail", "pass"])
        self.assertEqual(moved["plan"], "B")
        self.assertEqual(moved["escalations"], 0)
        self.assertTrue(moved["passed"])
        with self.assertRaises(PlanError):
            require_plan_b({"title": "bare"})
        require_plan_b({"plan_b": "reuse the table"})
        require_plan_b({"no_plan_b_reason": "the only path is the one named"})
        self.assertFalse(cannot_build_allowed(1))
        self.assertTrue(cannot_build_allowed(2))

    def test_caps_become_cannot_build_without_a_model_call(self):
        class Boom(Council):
            def review(self, evidence):
                raise AssertionError("model was called")

        with tempfile.TemporaryDirectory() as raw:
            conn = open_db(Path(raw) / "tracker.db")
            prepare(conn)
            for _ in range(3):
                insert_escalation(conn, "barn", "m1", "continue", "2026-12-18T00:00:00Z")
            fourth = decide(conn, "barn", "m1", "continue", {"signature": "x"}, council=Boom())
            self.assertEqual(fourth["verdict"], "cannot_build")
            self.assertEqual(fourth["model_calls"], 0)
            self.assertEqual(fourth["owner_messages"], 1)
            again = decide(conn, "barn", "m1", "continue", {"signature": "x"}, council=Boom())
            self.assertEqual(again["owner_messages"], 0)
            self.assertEqual(owner_message_count(conn, "barn", "m1"), 1)
            for index in range(6):
                insert_escalation(conn, "yard", f"m{index}", "continue", "2026-12-18T00:00:00Z")
            seventh = decide(conn, "yard", "m9", "continue", {"signature": "x"}, council=Boom())
            self.assertEqual(seventh["verdict"], "cannot_build")
            self.assertEqual(owner_message_count(conn, "yard", "m9"), 1)
            with self.assertRaises(EscalationError):
                decide(conn, "fresh", "m1", "cannot_build", None, failed_plans=1)
            conn.close()

    def test_playbook_is_required_and_seeded_signature_leads(self):
        books = load_playbooks(SEEDS)
        self.assertGreaterEqual(len(books), 10)
        brief = heal_brief("council-json", books)
        self.assertIn("re-ask once with the validator error", brief[0])
        with self.assertRaises(ValueError):
            close_escalation("continue", None)
        close_escalation("continue", {"signature": "council-json"})

    def test_procedure_step_is_enforced_and_flagged(self):
        current = {"kind": "screen", "version": 2, "steps": ["reuse", "test"], "heals_before": 1}
        nxt = learn(current, "add_step", "write the undo file")
        self.assertEqual(nxt["version"], 3)
        self.assertIn("write the undo file", nxt["steps"])
        self.assertTrue(brief_includes(nxt, "reuse\ntest\nwrite the undo file"))
        self.assertEqual(auditor_miss(nxt, ["reuse", "test"]), "write the undo file")
        self.assertTrue(probation_flag([0, 0, 0, 0, 0], [2, 2, 2, 2, 2]))

    def test_pause_blocks_claims(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = sqlite3.connect(Path(raw) / "tracker.db")
            apply_dir(conn, MIGRATIONS, ["0021_brakes.sql"])
            ensure_control(conn)
            self.assertEqual(claim(conn, ["job"]), ["job"])
            pause(conn)
            self.assertEqual(claim(conn, ["job"]), [])
            conn.close()

    def test_heal_three_matches_the_accepted_tree(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            accepted = root / "accepted.txt"
            accepted.write_text("good\n")
            work = root / "work"
            work.mkdir()
            (work / "broken.txt").write_text("bad diff\n")
            result = fresh_start(work, accepted, "work order: add stock", ["fail one", "fail two", "fail three"])
            self.assertEqual(result["tree"], "good\n")
            self.assertIn("work order: add stock", result["brief"])
            self.assertIn("fail three", result["brief"])
            self.assertEqual(result["failed_diff"], "")
            self.assertFalse((work / "broken.txt").exists())

    def test_question_and_proxy(self):
        state = fresh()
        on_result(state, exit_code=3)
        self.assertEqual(state["question_to"], "andy")
        proxy_down(state, 1)
        self.assertTrue(state["parked"])
        self.assertFalse(state["owner_told"])
        proxy_down(state, 6)
        self.assertTrue(state["owner_told"])
        same = fresh()
        on_result(same, signature="a", root_cause="cache", committed=True)
        on_result(same, signature="b", root_cause="cache", committed=True)
        self.assertTrue(same["escalated"])


if __name__ == "__main__":
    unittest.main()
