import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.context_pack import allow_model_call, assemble, call_model, recent, record
from orchestrator.reply_gate import PHRASES, check, fallback, screen_all, spoken_reply, voice_call
from orchestrator.reply_shape import (
    accept_cite, ask, before_work, clear_pieces, guess_ref, require_action, require_cites,
    require_refs, require_searched, straight_line, vague,
)
from orchestrator.straight import catch_bluff, log_reply, note_failure, store_question, watch

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-18T12:00:00"
MESSAGE = "starter template for the ledger export"


def _pack():
    thread = [f"message {index}" for index in range(40)]
    other = recent(
        [
            {"text": "older owner note", "at": "2026-12-17T11:00:00"},
            {"text": "owner note today", "at": "2026-12-18T01:00:00"},
        ],
        NOW,
    )
    workspace = {"status": "building", "open_items": "gate", "last_proof": "proof-1", "complaints": "none"}
    recall = [f"hit {index}" for index in range(7)]
    ledger = ["the ledger export rule", "unrelated price"]
    ideas = [{"title": "starter template", "state": "later"}, {"title": "billing", "state": "live"}]
    return assemble("Owner card text", thread, other, workspace, recall, ledger, ideas, MESSAGE), thread


class PackRulesTest(unittest.TestCase):
    def test_the_pack_carries_each_section_and_is_stored_before_the_call(self):
        pack, thread = _pack()
        self.assertEqual(pack["entries"][0]["text"], "Owner card text")
        stored = [entry["text"] for entry in pack["entries"] if entry["kind"] == "thread"]
        self.assertEqual(stored, thread[-30:])
        self.assertEqual([entry["text"] for entry in pack["entries"] if entry["kind"] == "other"], ["owner note today"])
        workspace = next(entry["text"] for entry in pack["entries"] if entry["kind"] == "workspace")
        self.assertIn("building", workspace)
        self.assertIn("gate", workspace)
        self.assertIn("proof-1", workspace)
        self.assertIn("none", workspace)
        self.assertEqual(pack["recall"], [f"hit {index}" for index in range(5)])
        self.assertIn("the ledger export rule", [entry["text"] for entry in pack["entries"] if entry["kind"] == "ledger"])
        idea = next(entry for entry in pack["entries"] if entry["kind"] == "idea")
        self.assertEqual(idea["state"], "later")
        self.assertTrue(all(entry["id"] for entry in pack["entries"]))
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            pack_id = record(conn, "m1", "ceo", NOW, pack, MESSAGE)
            row = conn.execute("SELECT query, returned_ids FROM recall_log").fetchone()
            self.assertEqual(row[0], MESSAGE)
            self.assertEqual(row[1], "hit 0,hit 1,hit 2,hit 3,hit 4")
            built = conn.execute("SELECT built_at FROM context_packs WHERE id = ?", (pack_id,)).fetchone()[0]
            self.assertLess(built, "2026-12-18T12:00:01")
            call_model(conn, pack_id, "2026-12-18T12:00:01")
            with self.assertRaises(ValueError):
                call_model(conn, pack_id, "2026-12-18T11:00:00")
            with self.assertRaises(PermissionError):
                allow_model_call(None)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens) VALUES ('over', 'm2', 'ceo', ?, 'e', 2401)",
                    (NOW,),
                )
            columns = [item[1] for item in conn.execute("PRAGMA table_info(questions_asked)")]
            self.assertEqual(columns, ["id", "text", "embedding", "asked_at", "answer_message_id", "answer"])
            conn.close()

    def test_reply_shape_and_gate_refuse_the_bad_forms(self):
        require_cites({"cites": ["pack-1"]}, 1)
        with self.assertRaises(ValueError):
            require_cites({"cites": []}, 1)
        require_refs({"refs": [{"phrase": "that", "resolved_to": None, "candidates": ["a"]}]})
        require_action({"text": "on it", "action_id": "e1"}, {"e1"})
        with self.assertRaises(ValueError):
            require_action({"text": "done", "action_id": "missing"}, {"e1"})
        require_searched({"text": "not found", "searched": [{"source": "ledger", "query": "export", "hits": 0}]})
        for kind, value in (("pack", "p1"), ("tracker", "t1"), ("ledger", "l1"), ("state", "s1"), ("file", "abc")):
            accept_cite(kind, value)
        with self.assertRaises(ValueError):
            accept_cite("rumor", "x")
        with self.assertRaises(ValueError):
            guess_ref({"candidates": ["a", "b"], "resolved_to": "a", "deciding_id": None})
        guess_ref({"candidates": ["a", "b"], "resolved_to": "a", "deciding_id": "msg-1"})
        self.assertEqual(vague("Which one?", ["export"], []), "vague")
        self.assertEqual(vague("Is it export? And the price?", ["export"], []), "vague")
        self.assertEqual(vague("Is the price monthly?", [], ["is the price monthly?"]), "vague")
        echo = check("please make the export", "please make the export", [], 0, ["export"], "tracker", cites=[])
        self.assertEqual(echo["reason"], "echo")
        cited = check("please make the export", "please make the export", [], 0, ["export"], "tracker", cites=["export"])
        self.assertTrue(cited["ok"])
        unknown = check("the export is ready", "", [], 0, [], "tracker", cited=["nope"], known_ids={"export"})
        self.assertEqual(unknown["reason"], "made-up")
        bare = check("I'm not sure, I looked in the ledger", "", [], 0, [], "tracker")
        self.assertTrue(bare["ok"])
        phrases = json.loads((ROOT / "control" / "past_claim_phrases.json").read_text())
        for phrase in ("as you mentioned", "like we discussed", "I remember", "last time", "already done"):
            self.assertIn(phrase, phrases)
            self.assertIn(phrase, PHRASES)
        self.assertEqual(fallback(["export", "invoice"], "tracker"), "Do you mean export or invoice?")
        self.assertEqual(
            fallback([], "the ledger", "export"),
            "I looked in the ledger and found nothing called export. Is it a new idea, or does it go by another name?",
        )
        first = check("as we discussed, the export is done", "", [], 0, [], "tracker")
        self.assertEqual(first["reason"], "made-up")
        second = check("as we discussed, the export is done", "", [], 2, [], "the ledger", phrase="export")
        self.assertIn("found nothing called export", second["fallback"])
        phantom = screen_all(
            "it's looking for those step names now", ledger=[], actions=[], open_questions=[], bound=None, thread=[],
            kind="document", subject="export", searched=["chat", "ledger", "memory", "repo", "drive"], folders=[], found=[],
            owner_words="", answered=[], failures=0, matches=[], looked="tracker",
        )
        self.assertEqual(phantom["reason"], "phantom_action")
        missed = screen_all(
            "there's no export in the files", ledger=[], actions=[], open_questions=[], bound=None, thread=[],
            kind="document", subject="export", searched=["chat"], folders=["export"], found=[],
            owner_words="", answered=[], failures=0, matches=["kept"], looked="tracker",
        )
        self.assertEqual(missed["reason"], "not_found_unproven")
        self.assertEqual(ask(["a", "b"], ["ledger"], "export"), "Do you mean a or b?")
        self.assertEqual(ask(["a", "b", "c", "d"], ["ledger"], "export"), "Do you mean a, b, c?")
        self.assertIn("ledger", ask([], ["ledger"], "export"))
        pieces = clear_pieces([{"name": "gate", "clear": True}, {"name": "price", "clear": False}])
        self.assertEqual([piece["name"] for piece in pieces["started"]], ["gate"])
        self.assertEqual([piece["name"] for piece in pieces["waiting"]], ["price"])
        near = before_work("barn manager", ["barn managers"], ["gate"])
        self.assertIn("barn managers", near["question"])
        self.assertEqual(near["started"], [])
        narration = spoken_reply("looking that up", True, "", [], 0, [], "tracker")
        self.assertTrue(narration["narration"])
        gated = spoken_reply("I'm not sure", False, "", [], 0, [], "tracker")
        self.assertEqual(gated["reason"], "bare-doubt")
        with self.assertRaises(PermissionError):
            voice_call(None, "ready", "")
        self.assertTrue(voice_call("pack-1", "ready", "ship").get("ok"))
        self.assertEqual(straight_line(8, 1, 2, 0), "11 STRAIGHT ANSWERS 8 / 1 / 2 / 0")

    def test_a_failure_a_repeat_and_a_bluff_are_stored(self):
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            conn = connect(folder)
            pack, _thread = _pack()
            pack_id = record(conn, "m9", "ceo", NOW, pack, MESSAGE)
            log_id = log_reply(conn, pack_id, "2026-12-18T12:00:01", "pass", None, 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM grounding_log WHERE id = ?", (log_id,)).fetchone()[0], 1)
            cause = note_failure(conn, "made-up", NOW)
            self.assertIsNotNone(conn.execute("SELECT id FROM root_causes WHERE id = ?", (cause,)).fetchone())
            question = store_question(conn, "which export should I fix", "the ledger one", NOW)
            self.assertEqual(conn.execute("SELECT answer FROM questions_asked WHERE id = ?", (question,)).fetchone()[0], "the ledger one")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM owner_ledger WHERE quote = 'the ledger one'").fetchone()[0], 1)
            with self.assertRaises(ValueError):
                store_question(conn, "which export should I fix please", "again", NOW)
            self.assertTrue(watch(conn, 20, 1, 0, NOW))
            self.assertTrue(watch(conn, 20, 0, 1, NOW))
            self.assertFalse(watch(conn, 20, 0, 0, NOW))
            case = catch_bluff(conn, folder, "made-up", NOW)
            self.assertEqual(conn.execute("SELECT role FROM eval_cases WHERE id = ?", (case,)).fetchone()[0], "ceo")
            conn.close()


if __name__ == "__main__":
    unittest.main()
