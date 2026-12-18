"""Each red-verdict condition, planted alone, sets the page to RED."""

import json
import tempfile
import unittest
from pathlib import Path

from plants import connect
from reports.daily import write

CAUGHT = {"caught": True, "tag": "tool", "expect": "tool"}
NOW = "2026-12-18 01:00:00"


class VerdictTest(unittest.TestCase):
    def _page(self, directory: Path, now: str = NOW, canary: dict | None = None) -> str:
        return write(connect(directory), directory / "studio", now, canary or CAUGHT).read_text()

    def test_each_red_condition_on_its_own(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            (directory / "studio").mkdir()
            text = self._page(directory, canary={"caught": False, "tag": "gap", "expect": "tool"})
            self.assertIn("VERDICT: RED", text)
            self.assertIn("canary missed", text)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            (directory / "studio").mkdir()
            conn = connect(directory)
            conn.execute(
                "INSERT INTO workspaces (slug, title, summary, path, branch, created_at)"
                " VALUES ('workws', 'Work', 'a day of work', ?, 'branch-work', ?)",
                (str(directory / "work"), NOW),
            )
            conn.execute(
                "INSERT INTO events (id, workspace, kind, created_at) VALUES ('ev1', 'workws', 'gate', ?)",
                (NOW,),
            )
            conn.commit()
            text = self._page(directory)
            self.assertIn("tracker wrote no rows", text)
            conn.close()
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            (directory / "studio").mkdir()
            conn = connect(directory)
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, times_said, last_said_at)"
                " VALUES ('loud', 'm1', 'again', 3, ?)",
                (NOW,),
            )
            conn.commit()
            text = self._page(directory)
            self.assertIn("audit did not finish", text)
            conn.close()
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            studio = directory / "studio"
            (studio / "control").mkdir(parents=True)
            (studio / "control" / "loops.json").write_text(json.dumps([
                {"id": "self-watch", "every_minutes": 60, "live": True},
            ]))
            text = self._page(directory)
            self.assertIn("loop missed two runs", text)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            (directory / "studio").mkdir()
            text = self._page(directory, now="2026-12-18 12:00:00")
            self.assertIn("report is late", text)


if __name__ == "__main__":
    unittest.main()
