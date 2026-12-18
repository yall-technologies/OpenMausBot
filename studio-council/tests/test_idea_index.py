import json
import shutil
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.db.idea_io import get_meta, refs, rows_where, weekly
from orchestrator.idea_index import FIELDS, find, rebuild
from orchestrator.idea_lookup import answer, label, line_for, lookup, on_proposal, record_miss
from orchestrator.transcript_miner import report

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "control" / "ARCHIVE_LATER.json"


def _studio(directory: Path) -> Path:
    studio = directory / "studio"
    control = studio / "control"
    control.mkdir(parents=True)
    shutil.copy(ARCHIVE, control / "ARCHIVE_LATER.json")
    shutil.copy(ROOT / "control" / "archive.json", control / "archive.json")
    (control / "plan.json").write_text(json.dumps({"steps": [{"title": "Write the gate"}]}))
    (control / "built.json").write_text(json.dumps([
        {"id": "app-1", "title": "Gate screen", "link": "screen:gate", "state": "Done"},
        {"id": "app-0", "title": "Skipped", "link": "screen:skip", "state": "pending"},
    ]))
    docs = studio / "docs"
    docs.mkdir()
    (docs / "STUDIO_PRD.md").write_text("## Know the ground\n\nA heading.\n")
    return studio


class IdeaIndexTest(unittest.TestCase):
    def test_every_archive_id_is_indexed_and_the_two_searches_rank(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = _studio(directory)
            conn = connect(directory)
            self.assertGreater(rebuild(conn, studio), 12)
            wanted = [row["id"] for row in json.loads(ARCHIVE.read_text())]
            stored = set(refs(conn))
            for idea_id in wanted:
                self.assertIn(idea_id, stored)
            self.assertEqual(find(conn, "golden template")[0]["ref"], "A-03")
            self.assertEqual(find(conn, "subdomain")[0]["ref"], "A-13")
            card = get_meta(conn, "A-03")
            for field in FIELDS:
                self.assertIn(field, card)
            self.assertEqual(card["shelf"], "archive")
            plans = rows_where(conn, "plan")
            gate = next(row for row in plans if row["file"] == "plan.json")
            self.assertEqual(gate["step"], "Write the gate")
            self.assertTrue(line_for(gate).startswith("This is planned: plan.json, Write the gate."))
            self.assertTrue(any(row["file"] == "STUDIO_PRD.md" for row in plans))
            built = rows_where(conn, "built")
            self.assertEqual(built[0]["link"], "screen:gate")
            self.assertEqual(len(built), 1)
            self.assertEqual(line_for(built[0]), "This is already built: screen:gate.")
            dated = dict(card)
            dated["first_said_at"] = "2026-12-18"
            spoken = line_for(dated)
            self.assertTrue(spoken.startswith("We talked about this on 2026-12-18. It is later (A-03):"))
            self.assertIn("Want it plugged back in? It goes in at Phase 7.", spoken)
            index_sql = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'idea_index'").fetchone()[0]
            self.assertIn("fts5", index_sql.lower())
            columns = {row[1] for row in conn.execute("PRAGMA table_info(idea_lookups)")}
            self.assertTrue({"asked_at", "query", "hits_json", "answer_kind", "plugged_back", "was_miss"} <= columns)
            archive = json.loads((studio / "control" / "archive.json").read_text())
            archive.append({
                "id": "A-99", "title": "Added later", "body": "Added later", "tags": "added",
                "why": "added after the first build", "replug": "Phase 9", "state": "later",
                "source_file": "archive.json",
            })
            (studio / "control" / "archive.json").write_text(json.dumps(archive))
            rebuild(conn, studio)
            self.assertIn("A-99", refs(conn))
            self.assertEqual(label("what about a starter template"), "idea")
            self.assertEqual(label("ship the gate"), "ask")
            opened = lookup(conn, "what about a starter template for new apps?", "m1", NOW)
            self.assertTrue(opened["answer"].startswith("We looked at this in ARCHIVE_LATER.json"))
            self.assertIn("(A-03)", opened["answer"])
            self.assertEqual(opened["pack"][0]["entry"], "seen before")
            proposed = on_proposal(conn, "starter template", NOW)
            self.assertEqual(proposed["hits"][0]["ref"], "A-03")
            fresh = lookup(conn, "what about a horse-shoeing marketplace for Mars?", "m2", NOW)
            self.assertEqual(fresh["answer"], "This one is new.")
            self.assertEqual(fresh["pack"], [])
            cause = record_miss(conn, fresh["id"], NOW)
            self.assertTrue(cause)
            page = report(conn, studio)
            self.assertIn("13 MEMORY", page["line"])
            self.assertIn("misses 1", page["line"])
            counts = weekly(conn)
            self.assertEqual(counts["misses"], 1)
            self.assertGreaterEqual(counts["messages"], 3)
            self.assertIn("archive", counts["hits"])
            self.assertIn("new", counts["hits"])
            short = {"shelf": "plan", "file": "plan.json", "step": "Gate", "link": "", "why": "", "state": "planned", "replug": "", "ref": "p", "source_file": "plan.json", "first_said_at": None, "title": "Gate", "body": "Gate", "tags": ""}
            long = dict(card)
            self.assertLess(len(line_for(short)), len(line_for(long)))
            self.assertTrue(answer([long, short]).startswith("This is planned:"))
            self.assertNotIn("2026", opened["answer"])
            conn.close()


if __name__ == "__main__":
    unittest.main()
