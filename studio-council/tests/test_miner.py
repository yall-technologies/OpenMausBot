"""The night miner writes a ledger row and a fix only when the quote is in the turn."""

import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from test_improve import _studio
from orchestrator.db import mining_io
from orchestrator.db.failure_taxonomy import insert_taxonomy
from orchestrator.db.transcript_turns import insert_turn
from orchestrator.db.ids import new_id
from orchestrator.improve import ProposalRefused, propose
from orchestrator.ledger_audit import unlinked
from orchestrator.ledger_writer import add
from orchestrator.rule_provenance import blocked_addition, loaded, seed_texts, unloaded
from orchestrator.transcript_miner import mine

ROOT = Path(__file__).resolve().parents[1]
SEED = [
    "Security", "Privacy", "Child safety", "Payments", "AI safety", "Release",
    "deploy approval", "cannot build", "keys never committed", "agents never deploy",
    "hard rules 1 to 14, 17 and 18",
]


class MinerTest(unittest.TestCase):
    def test_correction_phrases_match_the_seed_list(self):
        phrases = json.loads((ROOT / "control" / "correction_phrases.json").read_text())
        self.assertEqual(phrases, [
            "I already told you", "didn't you just", "that's not true",
            "again", "do you know what", "go back through",
        ])

    def test_a_real_quote_writes_the_ledger_and_a_fix_and_a_miss_does_not(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            studio.mkdir()
            conn = connect(directory)
            self._turns(conn)
            conn.execute(
                "INSERT INTO inbox_raw (message_id, text, created_at) VALUES ('missed1', 'ship the missed gate', ?)",
                (NOW,),
            )
            proxy = studio / "proxy.log"
            result = mine(conn, studio, NOW, proxy, seats=[])
            self.assertIn("refused cloud", proxy.read_text())
            self.assertNotIn("connect ", proxy.read_text())
            self.assertIn("13 MEMORY", result["line"])
            quotes = [row["quote"] for row in mining_io.moments(conn)]
            self.assertIn("ship the gate on friday please", quotes)
            self.assertIn(None, quotes)
            labelled = conn.execute("SELECT COUNT(*) FROM mined_moments WHERE quote IS NOT NULL").fetchone()[0]
            self.assertGreaterEqual(labelled, 2)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM owner_ledger WHERE kind = 'correction'").fetchone()[0], 2)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM improvements").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM owner_ledger WHERE topic = 'missed.missed1'").fetchone()[0], 1)
            families = conn.execute("SELECT COUNT(*) FROM mined_moments WHERE family_of IS NOT NULL").fetchone()[0]
            self.assertGreaterEqual(families, 1)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM transcript_turns")
            with self.assertRaises(ValueError):
                mine(conn, studio, NOW, proxy, seats=[{"model": "qwen3-8b", "port": 8007}])
            conn.close()

    def test_a_stop_without_his_words_fails_the_fix_path(self):
        self.assertEqual(seed_texts(), SEED)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            conn = connect(directory)
            bare = new_id()
            mining_io.insert_rule(conn, {
                "id": bare, "file": "control/prompts/bare.txt", "locator": "1",
                "kind": "stop", "text": "Security", "source_ledger_id": None,
            })
            self.assertIn(bare, unloaded(conn))
            kept = add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", NOW)
            mining_io.insert_rule(conn, {
                "id": new_id(), "file": "control/prompts/gate.txt", "locator": "1",
                "kind": "stop", "text": "Security", "source_ledger_id": kept,
            })
            self.assertTrue(any(row["file"] == "control/prompts/gate.txt" for row in loaded(conn)))
            conn.execute("UPDATE owner_ledger SET valid_to = ? WHERE id = ?", (NOW, kept))
            self.assertEqual(loaded(conn), [])
            with self.assertRaises(ProposalRefused) as caught:
                propose(
                    conn, root=root, now=NOW, phoenix_url="http://127.0.0.1:9", kind="tool",
                    target_path="control/prompts/gate.txt", new_text="kind: stop\n",
                    case_text="description: stopcase\n", case_id="stopcase",
                    proposer="engineering", source="night",
                )
            self.assertIn("none of the Owner's words", str(caught.exception))
            self.assertIsNone(blocked_addition(conn, "control/prompts/other.txt", "---\n"))
            linked = add(conn, "ship.ask", "ship it", "ship it", "please ship it", "ask", NOW)
            lonely = add(conn, "lonely.ask", "leave it", "leave it", "please leave it", "ask", NOW)
            (root / "control" / "linked.txt").write_text(linked + "\n")
            missing = unlinked(conn, root)
            self.assertIn(lonely, missing)
            self.assertNotIn(linked, missing)
            conn.commit()
            completed = subprocess.run(
                ["python3", str(ROOT / "bin" / "ledger-audit"), "--db", str(directory / "tracker.db"), "--root", str(root)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(lonely, completed.stdout)
            self.assertIn("unlinked", completed.stdout)
            conn.close()

    def _turns(self, conn) -> None:
        rows = [
            ("a", "owner", "ship the gate on friday please", "yes", None),
            ("b", "owner", "ship the gate on friday please now", "yes", None),
            ("c", "owner", "ship the gate on friday please today", "yes", None),
            ("d", "owner", "alpha beta gamma delta epsilon", "yes", None),
            ("e", "owner", "alpha beta gamma delta zeta", "yes", None),
            ("held1", "engineering", "held back", "held", "msg"),
            ("rej1", "engineering", "rejected reply", "rejected", "msg"),
        ]
        for index, (turn_id, speaker, text, delivered, source) in enumerate(rows):
            insert_turn(conn, {
                "id": turn_id, "speaker": speaker, "text": text, "said_at": f"2026-12-18 01:00:{index:02d}",
                "delivered": delivered, "source_id": source, "spoken": 0,
            })
        insert_taxonomy(conn, "repeated", "the owner said it again", NOW, "ship the gate")


if __name__ == "__main__":
    unittest.main()
