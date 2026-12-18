import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.complaints import file_complaint
from orchestrator.context_pack import build
from orchestrator.db.owner_right import windows
from orchestrator.gear import heads_up, line_for, may_ask, phone_started, small_slice, started_line, widest
from orchestrator.recall_judge import judge
from orchestrator.verdicts import PHRASES, record
from orchestrator.work_rules import (
    accept_council, accept_outcome, begin_hands, brief, close_note, file_length, mark_step,
    night_first, pack_text, reach_ten, record_causes, remember_recall, review_merge, worker_result,
)

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-18T12:00:00"


class WorkRulesTest(unittest.TestCase):
    def test_caps_reviews_and_gears(self):
        self.assertEqual(brief("word " * 3000).split()[0], "word")
        with self.assertRaises(ValueError):
            brief("word " * 3001)
        with self.assertRaises(ValueError):
            pack_text("word " * 2401)
        with self.assertRaises(ValueError):
            build(["word " * 2401], [], [])
        with self.assertRaises(ValueError):
            worker_result("word " * 301)
        with self.assertRaises(ValueError):
            file_length(301)
        file_length(300)
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            missing = folder / "missing.py"
            with self.assertRaises(FileNotFoundError):
                begin_hands([missing])
            present = folder / "accept.py"
            present.write_text("def test_ok():\n    assert True\n")
            begin_hands([present])
            locked = folder / "locked.py"
            locked.write_text("keep\n")
            locked.chmod(0o444)
            with self.assertRaises(OSError):
                locked.write_text("changed\n")
            os.chmod(locked, 0o644)
        with self.assertRaises(ValueError):
            review_merge("looks fine")
        review_merge("Would a maintainer of this repo merge this as it is: yes, it fits")
        self.assertEqual(accept_outcome("spec_conflict"), "spec_conflict")
        self.assertIsNone(heads_up("", ""))
        self.assertEqual(heads_up("a default", ""), "Heads-up: a default")
        for fact in ("different_files", "replaces_ledger", "claim_false", "guessed_term"):
            choice = small_slice(fact)
            self.assertEqual(choice["gear"], 2)
            self.assertNotIn("?", choice["line"])
            self.assertTrue(choice["slice"])
        self.assertIn("pull", line_for("named_parked"))
        with self.assertRaises(ValueError):
            may_ask(in_sources=True, only_owner=True, different_builds=True, first_look_settles=False)
        may_ask(in_sources=False, only_owner=True, different_builds=True, first_look_settles=False)
        two = started_line(["building", "parked"])
        fifteen = started_line(["building"] * 10 + ["parked"] * 3 + ["rule"] * 2)
        self.assertEqual(two, "Started 2: 1 building, 1 parked, 0 rule saved.")
        self.assertNotIn("?", fifteen)
        self.assertTrue(fifteen.startswith("Started 15:"))
        self.assertEqual(phone_started(["building", "parked"]), two)
        shown = widest([
            {"name": "a", "reach": 1, "undoable": 1},
            {"name": "b", "reach": 9, "undoable": 0},
            {"name": "c", "reach": 4, "undoable": 1},
            {"name": "d", "reach": 3, "undoable": 1},
        ])
        self.assertEqual([row["name"] for row in shown], ["b", "c", "d"])
        self.assertEqual(shown[0]["gear"], 3)

    def test_tracker_rows_and_views(self):
        phrases = json.loads((ROOT / "control" / "verdict_phrases.json").read_text())
        self.assertEqual(PHRASES, phrases)
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            self.assertEqual(mark_step(conn, "app1", "item", 5, NOW, "proof"), "out_of_order")
            self.assertEqual(mark_step(conn, "app1", "item", 1, NOW, "proof"), "done")
            reach_ten(conn, "app1", "late", NOW, "proof-10")
            skipped = conn.execute(
                "SELECT status FROM step_runs WHERE item_id = 'late' AND step = 3"
            ).fetchone()[0]
            self.assertEqual(skipped, "skipped")
            ratio = conn.execute(
                "SELECT ratio FROM v_step_compliance WHERE workspace = 'app1' AND day = '2026-12-18'"
            ).fetchone()[0]
            self.assertGreater(ratio, 0)
            remember_recall(conn, "the gate", ["hit-1"], NOW)
            self.assertEqual(conn.execute("SELECT query FROM recall_log").fetchone()[0], "the gate")
            with self.assertRaises(ValueError):
                accept_council({"text": "done"})
            accept_council({"text": "done", "used_memory": []})
            self.assertEqual(judge(True, True, False), "hit")
            self.assertEqual(judge(False, True, False), "unused")
            self.assertEqual(judge(False, False, True), "miss")
            self.assertEqual(judge(False, False, False), "gap")
            conn.execute(
                "INSERT INTO recall_log (id, query, returned_ids, outcome) VALUES ('h', 'q', '[]', 'hit')"
            )
            conn.execute(
                "INSERT INTO recall_log (id, query, returned_ids, outcome) VALUES ('g', 'q', '[]', 'gap')"
            )
            hit_rate, gaps = conn.execute("SELECT hit_rate, gaps FROM v_recall").fetchone()
            self.assertEqual(hit_rate, 1)
            self.assertEqual(gaps, 1)
            close_note("Shipped the gate. Say right, partly or wrong.")
            with self.assertRaises(ValueError):
                close_note("Shipped the gate.")
            conn.execute(
                "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at, counted)"
                " VALUES ('right-now', 'm-right', 'item', 'item-1', 'right', 'one_word', 'right', ?, 1)",
                (NOW,),
            )
            conn.execute(
                "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at, counted)"
                " VALUES ('wrong-old', 'm-old', 'item', 'item-1', 'wrong', 'one_word', 'wrong', '2026-11-28T12:00:00', 1)"
            )
            found = windows(conn, NOW)
            self.assertEqual(found["7"]["right_share"], 1)
            self.assertEqual(found["30"]["right_share"], 0.5)
            self.assertEqual(found["30"]["right_with_half"], 0.5)
            self.assertTrue(record(conn, "m-wrong", "item-1", "wrong", NOW))
            source = conn.execute("SELECT source FROM owner_verdicts WHERE message_id = 'm-wrong'").fetchone()[0]
            self.assertEqual(source, "one_word")
            self.assertFalse(record(conn, "m-swear", "item-1", "damn", NOW))
            self.assertTrue(record(conn, "m-phrase", "item-1", "this is wrong", NOW))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO owner_verdicts (id, message_id, target_kind, target_id, verdict, source, words, created_at)"
                    " VALUES ('bad', 'm', 'nope', 'item-1', 'wrong', 'one_word', 'wrong', ?)",
                    (NOW,),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO recall_log (id, query, returned_ids, outcome) VALUES ('bad', 'q', '[]', 'maybe')"
                )
            causes = record_causes(conn, NOW)
            self.assertEqual(len(causes), 5)
            same = file_complaint(conn, "the gate is late", NOW)
            conn.execute("UPDATE complaints SET status = 'fixed' WHERE id = ?", (same,))
            again = file_complaint(conn, "the gate is late", NOW)
            self.assertEqual(again, same)
            status, times = conn.execute("SELECT status, times_said FROM complaints WHERE id = ?", (same,)).fetchone()
            self.assertEqual(status, "recurred")
            self.assertEqual(times, 2)
            other = file_complaint(conn, "zzzz unique words", NOW)
            self.assertNotEqual(other, same)
            ordered = night_first([
                {"id": "quiet", "times_said": 1, "status": "open", "fixed_at": None},
                {"id": "hot", "times_said": 2, "status": "open", "fixed_at": None},
                {"id": "old", "times_said": 3, "status": "fixed", "fixed_at": "2026-11-01"},
            ], "2026-12-18")
            self.assertEqual(ordered[0]["id"], "hot")
            self.assertNotIn("old", [row["id"] for row in ordered])
            columns = [row[1] for row in conn.execute("PRAGMA table_info(recall_log)")]
            self.assertIn("outcome", columns)
            for piece in ("kernels", "private-repo", "backend", "builder-prompt", "run-side", "report-time", "first-user"):
                row = conn.execute(
                    "SELECT question, choice, why, undoable, change_word FROM owner_defaults WHERE piece_id = ?",
                    (piece,),
                ).fetchone()
                self.assertTrue(all(row))
            conn.close()


if __name__ == "__main__":
    unittest.main()
