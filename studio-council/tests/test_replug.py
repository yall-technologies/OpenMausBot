import shutil
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.db.idea_io import get_meta, parked_for, work_for
from orchestrator.idea_index import rebuild
from orchestrator.idea_lookup import lookup
from orchestrator.replug import accept_cut, finish, plug

ROOT = Path(__file__).resolve().parents[1]


class ReplugTest(unittest.TestCase):
    def test_yes_after_a03_creates_phase_7_and_the_row_stays(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            (studio / "control").mkdir(parents=True)
            shutil.copy(ROOT / "control" / "archive.json", studio / "control" / "archive.json")
            conn = connect(directory)
            rebuild(conn, studio)
            opened = lookup(conn, "what about a starter template for new apps?", "m1", NOW)
            with self.assertRaises(ValueError):
                accept_cut({"idea": "A-03", "source": "archive", "why": "later", "bring_back": "yes"})
            accept_cut({"idea": "A-03", "source": "archive", "why": "later", "bring_back": "yes", "tags": "kit", "replug": "Phase 7"})
            done = plug(conn, "A-03", "yes", opened["id"], NOW)
            self.assertEqual(done["phase"], "Phase 7")
            self.assertEqual(done["state"], "planned")
            self.assertEqual(done["rows"], done["before"])
            self.assertEqual(work_for(conn, "A-03")["phase"], "Phase 7")
            self.assertEqual(get_meta(conn, "A-03")["state"], "planned")
            self.assertEqual(parked_for(conn, "A-03"), ["returned"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM owner_ledger WHERE topic = 'idea.A-03'").fetchone()[0], 1)
            finished = finish(conn, "A-03", NOW)
            self.assertEqual(finished["state"], "back_in")
            self.assertEqual(finished["rows"], finished["before"])
            self.assertEqual(get_meta(conn, "A-03")["state"], "back_in")
            conn.close()


if __name__ == "__main__":
    unittest.main()
