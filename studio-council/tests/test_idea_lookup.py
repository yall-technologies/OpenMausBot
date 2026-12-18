import shutil
import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from orchestrator.idea_index import rebuild
from orchestrator.idea_lookup import lookup

ROOT = Path(__file__).resolve().parents[1]


class IdeaLookupTest(unittest.TestCase):
    def test_a_starter_template_opens_on_a03_and_mars_is_new(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            (studio / "control").mkdir(parents=True)
            shutil.copy(ROOT / "control" / "archive.json", studio / "control" / "archive.json")
            conn = connect(directory)
            rebuild(conn, studio)
            starter = lookup(conn, "what about a starter template for new apps?", "m1", NOW)
            self.assertTrue(starter["answer"].startswith("We looked at this in ARCHIVE_LATER.json"))
            self.assertIn("(A-03)", starter["answer"].splitlines()[0])
            mars = lookup(conn, "what about a horse-shoeing marketplace for Mars?", "m2", NOW)
            self.assertTrue(mars["answer"].startswith("This one is new."))
            conn.close()


if __name__ == "__main__":
    unittest.main()
