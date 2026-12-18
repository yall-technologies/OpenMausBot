"""Phase 3 brief compiler, race lines, situation view, and the code pack."""

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.brief_check import BriefError
from orchestrator.brief_compiler import compile_brief, handoff_ok, split_by_size, strip_unsourced
from orchestrator.brief_examples import ENGINEERING, GROWTH, OWNER_B46, judgments
from orchestrator.brief_roles import RACE_LINES, TEMPLATE_ROLES
from orchestrator.brief_text import consecutive_match, similarity
from orchestrator.code_pack import build_pack
from orchestrator.db.apply_sql import apply_dir
from orchestrator.db.call_io import insert_call, insert_shadow
from orchestrator.metric_gate import metric_errors, offer_errors, research_brief_errors
from orchestrator.paths import ROOT
from orchestrator.perspectives import assign, chairman_line, covered
from orchestrator.prompt_shadow import call_row, shadow_outcome
from orchestrator.proposal_gate import proposal_errors
from orchestrator.situation_view import build_situation, result_states_change
from orchestrator.work_order import OrderError, accept_result, check_order, hands_verdict, locked_unchanged

MIGRATIONS = ROOT / "db" / "migrations"
SCHEMAS = ROOT / "control" / "schemas"
TEMPLATES = ROOT / "control" / "brief_templates"


def schema_ok(document: dict, schema: dict) -> bool:
    for key in schema["required"]:
        value = document.get(key)
        if value is None or value == "" or value == []:
            return False
    return True


class BriefPhaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name) / "wt"
        barn = self.work / "web" / "app" / "(app)" / "barn"
        barn.mkdir(parents=True)
        (barn / "page.tsx").write_text("export function BarnPage() { return null }\n")
        (self.work / "web" / "components" / "barn").mkdir(parents=True)
        (self.work / "web" / "components" / "barn" / "Stock.tsx").write_text("export function Stock(level) { return level }\n")
        (self.work / "web" / "components" / "barn" / "List.tsx").write_text("export function List() { return null }\n")
        self.conn = sqlite3.connect(Path(self.tmp.name) / "tracker.db")
        apply_dir(self.conn, MIGRATIONS, ["0001_studio_core.sql", "0020_briefs.sql"])
        self.conn.execute("CREATE TABLE supplies (id TEXT, reorder_level TEXT)")
        self.situation = build_situation(
            [{"title": "supplies", "status": "open"}],
            ["web/app/(app)/barn/page.tsx"],
            ["engineering -> growth"],
            ["root cause: page.tsx stock check"],
            "P80 Friday",
            "pass",
        )

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def _compile(self, brief, siblings=None, pack=None):
        return compile_brief(
            brief,
            owner_text=OWNER_B46,
            worktree=self.work,
            milestone="m1",
            conn=self.conn,
            siblings=siblings,
            situation=self.situation,
            recall_ids=["mem-1", "mem-2", "mem-3", "mem-4", "mem-5"],
            ledger_rows=[{"id": "L1", "quote": "know before the feed runs out"}],
            pack=pack,
        )

    def test_b46_briefs_are_specific_and_stored(self):
        pack = build_pack(
            [self.work / "web" / "components" / "barn" / "Stock.tsx"],
            ["supplies"],
            self.conn,
            ["pytest"],
        )
        engineering = self._compile(judgments("engineering"), pack=pack)
        growth = self._compile(judgments("growth"), siblings=[engineering["text"]])
        self.assertLess(similarity(engineering["text"], growth["text"]), 0.80)
        for result in (engineering, growth):
            self.assertLess(consecutive_match(OWNER_B46, result["text"]), 12)
            self.assertTrue(result["path"].is_file())
            self.assertEqual(result["path"].read_text(), result["text"])
        row = self.conn.execute("SELECT hash, memory_ids FROM briefs WHERE role = 'engineering'").fetchone()
        self.assertEqual(row[0], engineering["hash"])
        self.assertEqual(json.loads(row[1]), ["mem-1", "mem-2", "mem-3", "mem-4", "mem-5"])
        self.assertIn("signatures", engineering["text"])
        self.assertIn("reorder_level", engineering["text"])
        self.assertIn("Sibling example:", engineering["text"])
        self.assertIn("Stock", engineering["text"])
        for line in (
            "What is going on:",
            "Where things are:",
            "What is connected:",
            "What problems exist:",
            "Will it work:",
        ):
            self.assertIn(line, engineering["text"])
        self.assertIn("root cause: page.tsx stock check", engineering["text"])
        self.assertIn("supplies (open)", engineering["text"])
        self.assertIn("web/app/(app)/barn/page.tsx", engineering["text"])
        self.assertIn("engineering -> growth", engineering["text"])
        self.assertIn("forecast P80 Friday; last verdict pass", engineering["text"])

    def test_missing_field_and_missing_path_are_refused(self):
        empty = dict(ENGINEERING)
        empty["goal"] = ""
        with self.assertRaises(BriefError):
            self._compile(empty)
        missing = dict(ENGINEERING)
        missing["context"] = list(ENGINEERING["context"]) + ["web/no/such.ts"]
        with self.assertRaises(BriefError):
            self._compile(missing)

    def test_thirteen_owner_words_and_near_copy_are_refused(self):
        copied = dict(ENGINEERING)
        copied["why"] = "I want a barn supply tracker so people stop running out of feed today"
        with self.assertRaises(BriefError):
            self._compile(copied)
        twin = dict(ENGINEERING)
        first = self._compile(judgments("engineering"))
        with self.assertRaises(BriefError):
            self._compile(twin, siblings=[first["text"]])

    def test_templates_perspectives_race_and_proposal(self):
        for role in TEMPLATE_ROLES:
            text = (TEMPLATES / f"{role}.md").read_text()
            self.assertLessEqual(len(text.splitlines()), 300)
            for line in RACE_LINES:
                self.assertIn(line, text)
            if role != "hands":
                self.assertIn("builds the case", text)
                self.assertIn("tries to break it", text)
                self.assertIn("person on the receiving end", text)
        self.assertIn("assumptions", (TEMPLATES / "engineering.md").read_text())
        events = [f"event-{i}" for i in range(30)]
        self.assertTrue(covered(events))
        self.assertIn("Chairman:", chairman_line(events[0]))
        shifts = {tuple(assign(event).values()) for event in events}
        self.assertGreaterEqual(len(shifts), 3)
        self.assertIn("requirement_owner", proposal_errors({"requirement_owner": "the PRD", "prevents": "x", "parking_considered": "y"}))
        self.assertEqual(proposal_errors({"requirement_owner": "seat 12", "prevents": "x", "parking_considered": "y"}), [])

    def test_offer_metric_and_research_lines(self):
        self.assertEqual(offer_errors({"kind": "offer", "check": ""}), ["no runnable check"])
        self.assertEqual(offer_errors({"kind": "offer", "check": "pytest"}), [])
        self.assertIn("source", metric_errors({"name": "cash", "definition": "received", "owner": "money", "target": "1"}))
        self.assertEqual(metric_errors({field: "x" for field in ("name", "definition", "source", "owner", "target")}), [])
        research = (TEMPLATES / "research.md").read_text()
        self.assertEqual(research_brief_errors(research), [])
        self.assertIn("minimum number of sources", research_brief_errors("sources allowed only"))

    def test_schema_size_rule_handoff_and_stop_strip(self):
        brief_schema = json.loads((SCHEMAS / "brief.schema.json").read_text())
        self.assertTrue(schema_ok(ENGINEERING, brief_schema))
        self.assertFalse(schema_ok({"role": "engineering"}, brief_schema))
        plan = {
            "promise": "Know before the feed runs out",
            "headlines": ["See stock", "Reorder in time", "One barn"],
            "announcement": "Stock now shows in the barn.",
            "channel_tests": [{"channel": "in-app", "target": 10}, {"channel": "email", "target": 5}, {"channel": "barn", "target": 3}],
        }
        self.assertTrue(schema_ok(plan, json.loads((SCHEMAS / "growth_plan.schema.json").read_text())))
        chunks = split_by_size([ENGINEERING, GROWTH, ENGINEERING], limit=2)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(len(chunks[0]), 2)
        sent = "brief body"
        self.assertFalse(handoff_ok(sent, sent + " "))
        self.assertTrue(handoff_ok(sent, sent))
        stripped = strip_unsourced("keep this\nstop the build now", [])
        self.assertNotIn("stop the build", stripped)

    def test_situation_result_and_prompt_shadow(self):
        self.assertFalse(result_states_change("done"))
        self.assertTrue(result_states_change("changed in the picture: stock column"))
        row = call_row("p1", "prompt", "template", "deepseek-v4.1-flash:1214", "engineering", "breaker", "2026-12-18T00:00:00Z")
        for field in ("prompt_id", "prompt_hash", "template_hash", "model", "seat", "point_of_view"):
            self.assertTrue(row[field])
        insert_call(self.conn, row)
        stored = self.conn.execute("SELECT prompt_id, prompt_hash, template_hash, model FROM call_rows").fetchone()
        self.assertEqual(stored[0], "p1")
        live = {"schema_valid_rate": 0.9, "true_objection_rate": 0.4, "would_merge": 0.8}
        worse = {"schema_valid_rate": 0.2, "true_objection_rate": 0.1, "would_merge": 0.1}
        outcome = shadow_outcome(live, worse)
        self.assertFalse(outcome["reached_trial"])
        self.assertFalse(outcome["delivered"])
        insert_shadow(self.conn, "abc", 0.2, 0.1, 0.1, outcome["reached_trial"])
        self.assertEqual(self.conn.execute("SELECT reached_trial FROM shadow_candidates").fetchone()[0], 0)

    def test_work_order_paths_and_spec_conflict(self):
        pack = build_pack(
            [self.work / "web" / "components" / "barn" / "Stock.tsx"],
            ["supplies"],
            self.conn,
            ["pytest"],
        )
        self.assertLess(pack["tokens"], 6000)
        self.assertIn("Stock(level)", pack["files"][0]["names"])
        with self.assertRaises(OrderError):
            check_order({"files": [{"path": "web/missing.ts", "action": "edit"}], "steps": []}, pack)
        check_order({"files": [{"path": "web/new.ts", "action": "create"}], "steps": []}, pack)
        self.assertEqual(hands_verdict({"names": ["reorder_level"]}, "export function Stock(level) { return level }"), "spec_conflict")
        self.assertEqual(hands_verdict({"names": ["Stock"]}, "export function Stock(level) { return level }"), "match")
        sample = self.work / "web" / "components" / "barn" / "Stock.tsx"
        digest = __import__("hashlib").sha256(sample.read_bytes()).hexdigest()
        self.assertTrue(locked_unchanged(sample, digest))
        sample.write_text(sample.read_text() + "\n")
        self.assertFalse(locked_unchanged(sample, digest))
        self.assertEqual(accept_result("only one line\n", 2), 2)
        self.assertEqual(accept_result("\n".join(f"line {i}" for i in range(30)) + "\n", 2), 3)

    def test_each_template_renders_and_ceo_carries_bp3(self):
        for role in TEMPLATE_ROLES:
            brief_role = "eng-exec" if role == "hands" else role
            brief = {
                "role": brief_role,
                "goal": f"Deliver the {role} outcome for barn stock.",
                "why": "Managers need this outcome before feed runs low.",
                "context": ["web/app/(app)/barn/"],
                "constraints": "Stay inside the barn area and the existing membership rule.",
                "out_of_scope": "Do not set a price and do not send SMS.",
                "output_format": "work_order.schema.json",
                "acceptance": [
                    "A barn member can see the result.",
                    "Another barn sees zero rows.",
                    "The named check exits 0.",
                ],
                "questions": [{
                    "text": "Is the first audience existing barn users?",
                    "ask_whom": "owner",
                    "default": "existing barn users",
                }],
                "expert_frame": "A practitioner in this role checks the risk before the change.",
            }
            result = self._compile(brief)
            self.assertIn(f"# Brief {role}", result["text"])
            self.assertLess(consecutive_match(OWNER_B46, result["text"]), 12)
            if role == "ceo":
                self.assertIn("BP-3", result["text"])
                self.assertIn("Chain:", result["text"])
        for target in ("assumptions", "missing options", "knock-on effects", "the worst case"):
            self.assertIn(target, (TEMPLATES / "money.md").read_text())


if __name__ == "__main__":
    unittest.main()
