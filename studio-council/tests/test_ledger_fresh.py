import sqlite3
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.correction_sweep import receive
from orchestrator.db.reply_claims import claim
from orchestrator.db.transcript_turns import insert_turn
from orchestrator.db.list_ledger import history
from orchestrator.ledger_writer import add
from orchestrator.miner_rules import (
    append_lesson, catch_gate, cluster_unlabelled, copy_cloud, fix_heard, improve_loop,
    memory_line, outside_recorders, pack_rows, profile, remember, rewrite_playbook, shadow,
    stores, write_rewords,
)
from orchestrator.one_answer import (
    answer, bare_yes, finish_phone, holding_lines, interrupt, phone, speak_council, write_ledger,
)
from orchestrator.reply_gate import check
from orchestrator.transcript_miner import _flag, mine

NOW = "2026-12-18T12:00:00"


def _turn(turn_id, speaker, text, source=None):
    return {"id": turn_id, "speaker": speaker, "text": text, "source_id": source}


class LedgerFreshTest(unittest.TestCase):
    def test_flags_phone_and_schema(self):
        self.assertEqual(_flag([], _turn("o", "owner", "I already told you the gate"))[0], "correction phrase")
        repeated = _flag([_turn("o1", "owner", "ship the gate on friday")], _turn("o2", "owner", "ship the gate on friday"))
        self.assertEqual(repeated[0], "repeated")
        question = _flag(
            [_turn("b1", "engineering", "Which export should I fix?")],
            _turn("b2", "engineering", "Which export should I fix?"),
        )
        self.assertEqual(question[0], "repeated question")
        status = _flag(
            [_turn("b1", "engineering", "the work is under way")],
            _turn("b2", "engineering", "are you actually running it?"),
        )
        self.assertEqual(status[0], "status question")
        split = _flag([_turn("b1", "engineering", "local first")], _turn("b2", "engineering", "cloud first"))
        self.assertEqual(split[0], "split")
        twins = _flag([_turn("b1", "office", "first", "m1")], _turn("b2", "engineering", "second", "m1"))
        self.assertEqual(twins[0], "two answers")
        self.assertIsNone(twins[2])
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            conn = connect(folder)
            for delivered in ("yes", "held", "dropped", "rejected", "shadow"):
                insert_turn(conn, {
                    "id": delivered, "speaker": "owner", "text": delivered, "said_at": NOW, "delivered": delivered,
                })
            found = {row[0] for row in conn.execute("SELECT delivered FROM transcript_turns")}
            self.assertEqual(found, {"yes", "held", "dropped", "rejected", "shadow"})
            self.assertEqual(fix_heard(conn, "yes", "yes please"), "yes")
            self.assertEqual(conn.execute("SELECT text_corrected FROM transcript_turns WHERE id = 'yes'").fetchone()[0], "yes please")
            self.assertEqual(copy_cloud(conn), 5)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM transcript_cloud").fetchone()[0], 5)
            with self.assertRaises(sqlite3.IntegrityError) as caught:
                conn.execute("DELETE FROM transcript_turns WHERE id = 'yes'")
            self.assertIn("transcripts are append-only", str(caught.exception))
            self.assertTrue(claim(conn, "msg", "office", NOW))
            self.assertFalse(claim(conn, "msg", "engineering", NOW))
            self.assertEqual(conn.execute("SELECT state FROM reply_claims WHERE message_id = 'msg'").fetchone()[0], "holding")
            first = answer(conn, "owned", "office", "the gate failed", ["case-1"], NOW)
            second = answer(conn, "owned", "engineering", "same", ["case-1"], NOW)
            added = answer(conn, "owned", "qa-release", "new", ["case-2"], NOW)
            self.assertEqual(second["dropped"], 1)
            self.assertTrue(added["addition"])
            self.assertEqual(first["delivered"], "the gate failed")
            phone(conn, "call", holding_lines()[0], NOW)
            self.assertEqual(phone(conn, "call", holding_lines()[0], NOW)["state"], "holding")
            self.assertIsNone(phone(conn, "call", "the barn is open", NOW)["spoken"])
            before = conn.execute("SELECT COUNT(*) FROM owner_ledger").fetchone()[0]
            with self.assertRaises(PermissionError):
                write_ledger()
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM owner_ledger").fetchone()[0], before)
            with self.assertRaises(PermissionError):
                finish_phone(conn, "call", "done")
            done = finish_phone(conn, "call", "done", pack_id="p1", gate_ok=True)
            self.assertEqual(done["state"], "answered")
            spoken = speak_council("checking the gate", "it passed", "event-1")
            self.assertEqual(spoken["action_id"], "event-1")
            self.assertEqual(interrupt(conn, "call", "first", "second")["spoken"], "first second")
            self.assertEqual(conn.execute("SELECT state FROM reply_claims WHERE message_id = 'call'").fetchone()[0], "cancelled")
            from orchestrator.db.reply_claims import insert_question
            insert_question(conn, "q1", "the price", NOW)
            started = bare_yes(conn, "yes", NOW)
            self.assertTrue(started["started"])
            self.assertEqual(conn.execute("SELECT answer FROM questions_asked WHERE id = 'q1'").fetchone()[0], "yes")
            self.assertIsNotNone(conn.execute("SELECT id FROM events WHERE id = 'yes-q1'").fetchone())
            insert_question(conn, "q2", "the date", NOW)
            insert_question(conn, "q3", "the name", NOW)
            self.assertIn("the date", bare_yes(conn, "yes"))
            kept = add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", NOW)
            conn.execute("UPDATE owner_ledger SET valid_to = ? WHERE id = ?", (NOW, kept))
            add(conn, "models.order", "still cloud", "still cloud", "he said still cloud", "decision", NOW)
            self.assertEqual(history(conn, "models.order")[0]["id"], kept)
            self.assertNotIn(kept, [row["id"] for row in pack_rows(profile([
                {"id": kept, "valid_to": NOW}, {"id": "live", "valid_to": None},
            ]))])
            case = receive(conn, folder, kept, "control/a.txt", "local first", NOW)
            self.assertTrue(case.startswith("sweep"))
            row_id = remember(conn, "voice.order", "speak once", "speak once", "please speak once", "fact", NOW)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM questions_asked WHERE text LIKE 'What is the current statement%'").fetchone()[0], 1)
            self.assertTrue(row_id)
            for kind in ("stale", "contradiction", "phantom_action", "re_ask"):
                self.assertTrue(catch_gate(conn, folder, kind, NOW))
            ids = write_rewords(conn, folder, "the gate was skipped", NOW)
            self.assertEqual(len(ids), 3)
            run = shadow(conn, "imp", "msg", "no", "yes", 50, 1, True, True, NOW)
            self.assertFalse(run["delivered"])
            self.assertTrue(run["promote"])
            self.assertFalse(shadow(conn, "imp", "msg2", "no", "yes", 49, 23, True, True, NOW)["promote"])
            self.assertFalse(shadow(conn, "imp", "msg3", "no", "yes", 50, 1, True, False, NOW)["promote"])
            steps = append_lesson([], "name the gate", "case-1")
            self.assertEqual(rewrite_playbook([], steps), steps)
            with self.assertRaises(ValueError):
                rewrite_playbook(steps, [])
            self.assertEqual(append_lesson(steps, "name the gate", "case-1")[-1]["case_id"], "case-1")
            proposed = cluster_unlabelled([{"id": str(i), "quote": None} for i in range(5)])
            self.assertEqual(len(proposed["examples"]), 5)
            self.assertTrue(proposed["via_fix"])
            self.assertEqual(improve_loop(["repeated"], ["family-1"])["triggers"], ["repeated"])
            with self.assertRaises(ValueError):
                improve_loop([], [])
            line, red = memory_line({
                "logged": 1, "replaced": 0, "corrections": 0, "came_back": 1, "two_answers": 0, "rules_none": 0,
            })
            self.assertIn("13 MEMORY", line)
            self.assertTrue(red)
            self.assertTrue(line.endswith(" RED"))
            quiet, not_red = memory_line({
                "logged": 1, "replaced": 0, "corrections": 0, "came_back": 0, "two_answers": 0, "rules_none": 0,
            })
            self.assertFalse(not_red)
            self.assertNotIn(" RED", quiet)
            first_fail = check("as we discussed, it is done", "", [], 0, [], "tracker")
            second_fail = check("as we discussed, it is done", "", [], 2, [], "the ledger", phrase="export")
            self.assertEqual(first_fail["reason"], "made-up")
            self.assertIn("found nothing called export", second_fail["fallback"])
            columns = {
                "rules_registry": ["id", "file", "locator", "kind", "text", "source_ledger_id"],
                "reply_claims": ["message_id", "bot", "claimed_at", "state", "reply_id"],
                "transcript_turns": ["id", "thread_id", "call_id", "speaker", "to_bot", "text", "text_corrected", "spoken", "audio_path", "said_at", "source_id", "delivered"],
                "failure_taxonomy": ["cause", "meaning", "added_at", "first_example"],
                "mined_moments": ["id", "turn_id", "trigger", "original_turn_id", "quote", "cause", "family_of", "ledger_id", "case_id", "mined_at"],
                "shadow_runs": ["id", "improvement_id", "message_id", "live_result", "shadow_result", "shadow_turn_id", "ran_at"],
            }
            for table, expected in columns.items():
                found_columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
                self.assertEqual(found_columns, expected, table)
            indexes = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")]
            self.assertIn("ledger_current", indexes)
            self.assertEqual(stores(), ("tracker.db",))
            self.assertEqual(outside_recorders(), [])
            studio = folder / "studio"
            studio.mkdir()
            proxy = studio / "proxy.log"
            with self.assertRaises(ValueError):
                mine(conn, studio, NOW, proxy, seats=[{"model": "qwen3-8b"}])
            conn.close()


if __name__ == "__main__":
    unittest.main()
