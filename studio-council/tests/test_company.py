import json
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.bot_route import COUNCILS
from orchestrator.company import (
    SEATS, accept_hands, advance, carry, clear_stop, gap_report, open_workspace, overrule,
    require_lookup, review_covers, reviewers, rubber_stamp, sign_off, specialist_is_session,
)
from orchestrator.council_call import take_reply
from orchestrator.council_turn import calls, inspector_calls
from orchestrator.db.coverage_io import missing_count, refuse_push
from orchestrator.db.turn_event import start_turn

ROOT = Path(__file__).resolve().parents[1]
RIPPLE = json.loads((ROOT / "control" / "ripple.json").read_text())
KINDS = (
    "a data field or table", "a screen or flow", "a shared piece", "a prompt, model or AI tool",
    "a price, plan or limit", "a payout or commission rule", "a prize or contest", "a message",
    "a permission or role", "anything minors can reach", "a public page", "an outside service",
    "removing or renaming", "the road to live",
)


class CompanyTest(unittest.TestCase):
    def test_turns_steps_and_who_may_act(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            start_turn(conn, "turn-1", "2026-12-18T00:00:00Z")
            self.assertEqual(conn.execute("SELECT kind FROM events WHERE id = 'turn-1'").fetchone()[0], "status")
            conn.close()
        with self.assertRaises(PermissionError):
            carry("ceo", "write")
        with self.assertRaises(PermissionError):
            carry("eng-exec", "decide")
        with self.assertRaises(PermissionError):
            carry("ceo", "call-bot")
        asked = []

        def ask(error):
            asked.append(error)
            return "still not json"

        failed = take_reply("nope", {"type": "object", "required": ["goal"]}, ask)
        self.assertEqual(len(asked), 1)
        self.assertTrue(failed["failed"])
        self.assertEqual(len(calls("ceo", True)), 11)
        self.assertEqual(len(calls("ceo", False)), 8)
        self.assertEqual(len(inspector_calls()), 4)
        with self.assertRaises(ValueError):
            accept_hands("fail")
        accept_hands("pass")
        advance(None, "ASK")
        advance("ASK", "PLAN")
        with self.assertRaises(ValueError):
            advance("ASK", "BUILD")
        self.assertEqual(open_workspace(), ["MAP", "WALK"])

    def test_seats_ripple_and_the_stop(self):
        for council, seats in SEATS.items():
            text = (ROOT / "control" / "souls" / f"{council}.md").read_text()
            if council == "inspector":
                self.assertIn("outside the company", text)
                continue
            for seat in seats:
                self.assertIn(str(seat), text)
        self.assertEqual(set(RIPPLE), set(KINDS))
        for kind, councils in RIPPLE.items():
            self.assertTrue(councils)
            self.assertTrue(all(name in COUNCILS for name in councils))
            self.assertEqual(reviewers([kind]), councils)
        with self.assertRaises(ValueError):
            require_lookup(["a data field or table"], ["ceo"])
        require_lookup(["a price, plan or limit", "a public page"], reviewers(["a price, plan or limit", "a public page"]))
        self.assertFalse(specialist_is_session("N-01"))
        with self.assertRaises(ValueError):
            review_covers(["N-01"], [])
        review_covers(["N-01"], ["N-01"])
        with self.assertRaises(ValueError):
            sign_off("not_applicable", "too short")
        sign_off("not_applicable", "I looked at the payment screen and found no change to sign")
        self.assertTrue(rubber_stamp(["not_applicable"] * 20))
        self.assertFalse(rubber_stamp(["not_applicable"] * 19 + ["pass"]))
        with self.assertRaises(PermissionError):
            overrule("screens", "")
        overrule("priority", "")
        overrule("screens", "qa-release showed the check failed")
        report = gap_report(["export", "read-only"], "read-only", "approve the export")
        self.assertEqual(report["picked"], "read-only")
        with self.assertRaises(ValueError):
            gap_report(["export"], "export", "approve")
        with self.assertRaises(PermissionError):
            clear_stop("continue")
        with self.assertRaises(PermissionError):
            clear_stop("merge")
        clear_stop("continue", owner_overrule=True)
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            conn.execute("INSERT INTO coverage_gaps (id, workspace, council) VALUES ('g1', 'app1', 'office')")
            self.assertEqual(missing_count(conn, "app1"), 1)
            self.assertEqual(missing_count(conn, "other"), 0)
            with self.assertRaises(PermissionError):
                refuse_push(conn, "app1")
            refuse_push(conn, "other")
            conn.close()


if __name__ == "__main__":
    unittest.main()
