import sqlite3
import unittest
from pathlib import Path

from orchestrator.conduct import PRINCIPLES, card
from orchestrator.file_gate import decide, soul_ok, wording
from orchestrator.flip_check import flip
from orchestrator.gear import FACTS, apply_no, bind_negative, gear_for, line_for, trust
from orchestrator.ledger_writer import add, extract
from orchestrator.proof_check import tick, work_outcome
from orchestrator.seat_table import accept, seat_lenses
from orchestrator.task_swap import flag_swap, owner_touches
from orchestrator.tune import router_can_be_disabled, tune

LEDGER = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019_owner_ledger.sql"


class WaveTest(unittest.TestCase):
    def test_file_gate(self):
        self.assertIn("STUDIO_PRD.md", decide("studio-council/plans/plan_v2.md"))
        self.assertIn("STUDIO_PRD.md", decide("studio-council/extra/note.md"))
        self.assertIsNone(decide("studio-council/scratch/job/anything.md"))
        self.assertIn("ledger id", wording("add a cap on spend", None))
        self.assertIsNone(wording("add a cap on spend", "L-1"))
        self.assertIn("dated", soul_ok("The rule changed on 2026-12-18."))
        self.assertIn("limit", soul_ok("word " * 601))
        self.assertIn("notes", decide("studio-council/bots/ceo/notes.md"))

    def test_proof_and_conflict(self):
        with self.assertRaises(ValueError):
            tick(None)
        tick("proof-1")
        self.assertEqual(work_outcome("show the name", "show the id"), "spec_conflict")

    def test_flip_gear_tune_seat_and_swap(self):
        self.assertEqual(flip("yes", "no", None), "rejected")
        self.assertEqual(flip("yes", "no", "test failed", evidence_kind="test"), "pass")
        self.assertEqual(flip("yes", "no", "he said so", evidence_kind="owner_decision"), "rejected")
        self.assertEqual(gear_for(False, True), 1)
        self.assertEqual(gear_for(True, False), 3)
        for fact in FACTS:
            self.assertNotIn("?", line_for(fact))
        pieces = ["a", "b", "c"]
        self.assertEqual(apply_no(pieces, 2, "changed"), ["a", "changed", "c"])
        self.assertIn(bind_negative(["one", "two", "three"]), ["one", "two", "three"])
        self.assertEqual(trust(2), 2)
        pinned = tune(70, 76, "glm-5.4", False)
        self.assertEqual(pinned["pinned"], "glm-5.4")
        self.assertEqual(pinned["explore"], "1/5")
        self.assertIsNone(tune(80, 81, "glm-5.4", True)["pinned"])
        self.assertFalse(router_can_be_disabled())
        for _ in range(1000):
            seated = seat_lenses({"deepseek-v4.1-flash:1214": 80, "glm-5.4": 10, "hy4": 70, "kimi-k3.1-pro": 70}, 60)
            self.assertNotIn("glm-5.4", seated)
        with self.assertRaises(ValueError):
            accept("kimi-k3.1-pro", "kimi-k3.1-pro")
        self.assertTrue(flag_swap([True, True]))
        self.assertFalse(flag_swap([True, False]))
        self.assertEqual(owner_touches([{"who": "owner", "after_start": True}, {"who": "owner", "after_start": True}, {"who": "andy", "after_start": True}]), 2)

    def test_conduct_card_and_ledger(self):
        text = card()
        self.assertEqual(len(PRINCIPLES), 15)
        self.assertLessEqual(len(text.split()), 350)
        conn = sqlite3.connect(":memory:")
        conn.executescript(LEDGER.read_text())
        conn.executescript(LEDGER.with_name("0019a_owner_terms_columns.sql").read_text())
        conn.executescript(LEDGER.with_name("0019b_owner_terms.sql").read_text())
        with self.assertRaises(ValueError):
            add(conn, "models.order", "Cloud first", "not in the message", "use the cloud models", "decision", "2026-12-18T00:00:00Z")
        add(conn, "models.order", "Cloud first", "use the cloud models", "please use the cloud models", "decision", "2026-12-18T00:00:00Z")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM owner_ledger")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE owner_ledger SET quote = 'other'")
        with self.assertRaises(ValueError):
            extract("qwen3-8b")
        heard = dict(conn.execute("SELECT heard, means FROM owner_terms"))
        self.assertEqual(heard["Olama"], "Ollama")
        self.assertEqual(heard["Hermosi"], "Hormozi")


if __name__ == "__main__":
    unittest.main()
