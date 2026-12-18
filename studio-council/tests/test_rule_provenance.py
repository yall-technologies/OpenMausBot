import subprocess
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from test_improve import _studio
from orchestrator.db.ids import new_id
from orchestrator.db.mining_io import insert_rule
from orchestrator.improve import ProposalRefused, propose
from orchestrator.ledger_audit import unlinked
from orchestrator.ledger_writer import add
from orchestrator.rule_provenance import seed_texts, stop_fires
from orchestrator.transcript_miner import report

ROOT = Path(__file__).resolve().parents[1]
SEED = [
    "Security", "Privacy", "Child safety", "Payments", "AI safety", "Release",
    "deploy approval", "cannot build", "keys never committed", "agents never deploy",
    "hard rules 1 to 14, 17 and 18",
]


class RuleProvenanceTest(unittest.TestCase):
    def test_an_unsourced_cap_fails_and_a_returned_mistake_turns_the_report_red(self):
        paragraph = ROOT.joinpath("docs", "STUDIO_PRD.md").read_text().split("What remains able to stop work", 1)[1].split("\n", 1)[0]
        self.assertEqual(seed_texts(), SEED)
        for item in SEED:
            self.assertIn(item, paragraph)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            conn = connect(directory)
            with self.assertRaises(ProposalRefused) as caught:
                propose(
                    conn, root=root, now=NOW, phoenix_url="http://127.0.0.1:9", kind="tool",
                    target_path="control/prompts/gate.txt", new_text="kind: cap\n",
                    case_text="description: capcase\n", case_id="capcase",
                    proposer="engineering", source="night",
                )
            self.assertIn("none of the Owner's words", str(caught.exception))
            kept = add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", NOW)
            rule_id = new_id()
            insert_rule(conn, {
                "id": rule_id, "file": "control/prompts/gate.txt", "locator": "2",
                "kind": "cap", "text": "Release", "source_ledger_id": kept,
            })
            self.assertTrue(stop_fires(conn, rule_id))
            conn.execute("UPDATE owner_ledger SET valid_to = ? WHERE id = ?", (NOW, kept))
            self.assertFalse(stop_fires(conn, rule_id))
            lonely = add(conn, "lonely.ask", "leave it", "leave it", "please leave it", "ask", NOW)
            self.assertIn(lonely, unlinked(conn, root))
            conn.commit()
            completed = subprocess.run(
                ["python3", str(ROOT / "bin" / "ledger-audit"), "--db", str(directory / "tracker.db"), "--root", str(root)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(lonely, completed.stdout)
            returned = add(conn, "back.gate", "ship the gate", "ship the gate", "please ship the gate", "correction", "2026-12-18 01:00:00")
            conn.execute(
                "INSERT INTO inbox_raw (message_id, text, created_at) VALUES ('again1', 'ship the gate once more', ?)",
                ("2026-12-18 02:00:00",),
            )
            conn.commit()
            page = report(conn, root)
            self.assertIn("13 MEMORY", page["line"])
            self.assertIn("came back 1", page["line"])
            self.assertTrue(page["red"])
            self.assertTrue(page["re_audit"])
            self.assertIsNotNone(returned)
            conn.close()


if __name__ == "__main__":
    unittest.main()
