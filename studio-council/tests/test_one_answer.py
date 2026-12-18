"""One delivered answer, a holding line, and one question when three are open."""

import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.db.reply_claims import claim_row, insert_question
from orchestrator.one_answer import answer, bare_yes, finish_phone, holding_lines, interrupt, phone

WHEN = "2026-12-18 01:00:00"
LATER = "2026-12-18 01:00:06"


class OneAnswerTest(unittest.TestCase):
    def test_two_bots_one_answer_and_a_cited_addition(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            first = answer(conn, "msg1", "office", "the gate failed", ["case-1"], WHEN)
            second = answer(conn, "msg1", "engineering", "it passed", ["case-1"], LATER)
            self.assertEqual(first["delivered"], "the gate failed")
            self.assertEqual(second["delivered"], None)
            self.assertEqual(second["dropped"], 1)
            added = answer(conn, "msg1", "qa-release", "a new cite", ["case-2"], LATER)
            self.assertTrue(added["addition"])
            self.assertEqual(added["delivered"], "a new cite")
            self.assertEqual(claim_row(conn, "msg1")["state"], "answered")
            conn.close()

    def test_the_phone_holds_then_answers_once(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            line = holding_lines()[0]
            held = phone(conn, "call1", line, WHEN)
            fact = phone(conn, "call1", "the barn is open", WHEN)
            self.assertEqual(held["spoken"], line)
            self.assertEqual(held["state"], "holding")
            self.assertIsNone(fact["spoken"])
            with self.assertRaises(PermissionError):
                finish_phone(conn, "call1", "The gate is caught.")
            done = finish_phone(conn, "call1", "The gate is caught.", pack_id="pack-1", gate_ok=True)
            self.assertEqual(done["state"], "answered")
            self.assertEqual(done["spoken"], "The gate is caught.")
            combined = interrupt(conn, "call2", "first words", "second words")
            phone(conn, "call2", line, WHEN)
            combined = interrupt(conn, "call2", "first words", "second words")
            self.assertEqual(combined["spoken"], "first words second words")
            for text in ("the price", "the date", "the name"):
                insert_question(conn, text.replace(" ", ""), text, WHEN)
            self.assertIn("the price", bare_yes(conn, "yes"))
            self.assertIn("the date", bare_yes(conn, "yes"))
            conn.close()


if __name__ == "__main__":
    unittest.main()
