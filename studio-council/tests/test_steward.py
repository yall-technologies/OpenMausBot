"""The document steward folds notes, proposes a merge, and fills line 14."""

import json
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.conduct_check import record
from orchestrator.db.conduct_io import cap_lines
from orchestrator.doc_steward import run
from orchestrator.ledger_writer import add

ROOT = Path(__file__).resolve().parents[1]
DOC = """## Gate

Changes in force here: the gate runs first

The section says the gate runs first and then stops.

The gate runs the named checks before anything ships to the owner today.

The gate runs the named checks before anything ships to the owner.

## Cited heading

Cited heading stays because a brief names it.

## Lonely heading

Lonely heading has no brief.

models.order = local first
"""


class StewardTest(unittest.TestCase):
    def test_fold_duplicate_conflict_and_line_14(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            document = studio / "docs" / "living.md"
            document.parent.mkdir(parents=True)
            document.write_text(DOC)
            (studio / "secret.txt").write_text("outside\n")
            conn = connect(directory)
            conn.execute(
                "INSERT INTO briefs (id, item_id, returned_ids, body, model, owner_words)"
                " VALUES ('brief1', 'item1', '[]', 'Cited heading', 'hands-a', 'Cited heading')"
            )
            add(conn, "models.order", "cloud first", "cloud first", "he said cloud first", "decision", NOW)
            result = run(conn, studio, NOW, document)
            text = document.read_text()
            self.assertNotIn("Changes in force here:", text)
            self.assertIn("the gate runs first", text)
            part7 = (studio / "docs" / "part7.md").read_text()
            self.assertIn("folded the note", part7)
            self.assertIn("Gate", part7)
            self.assertIn("The gate runs the named checks before anything ships to the owner today.", text)
            self.assertIn("The gate runs the named checks before anything ships to the owner.", text)
            self.assertEqual(len(result["proposals"]), 1)
            archive = json.loads((studio / "control" / "archive.json").read_text())
            self.assertEqual(archive["rows"][0]["id"], result["proposals"][0]["archive_id"])
            self.assertEqual(len(result["swept"]), 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM corrections_log").fetchone()[0], 1)
            self.assertIn("Lonely heading", result["uncited"])
            self.assertNotIn("Cited heading", result["uncited"])
            self.assertIn("14 CONDUCT", result["line"])
            self.assertIn("files ", result["sprawl"])
            self.assertIn("prd ", result["sprawl"])
            self.assertIn("parked ", result["sprawl"])
            self.assertIn("folded ", result["sprawl"])
            self.assertGreaterEqual(cap_lines(studio), 57)
            self.assertEqual(cap_lines(ROOT), 57)
            for code in ("E-1", "E-1", "E-2"):
                record(conn, studio, code, "office", "living.md", "merge the copy", NOW)
            rank = conn.execute(
                "SELECT e_code, COUNT(*) AS n FROM conduct_events GROUP BY e_code ORDER BY n DESC"
            ).fetchall()
            self.assertEqual(rank[0]["e_code"], "E-1")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM root_causes").fetchone()[0], 3)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM eval_cases").fetchone()[0], 3)
            conn.close()


if __name__ == "__main__":
    unittest.main()
