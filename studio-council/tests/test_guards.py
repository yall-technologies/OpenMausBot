import json
import subprocess
import unittest
from pathlib import Path

from orchestrator.guards import CANNOT, Refused, try_move, weekly

ROOT = Path(__file__).resolve().parents[1]
ROAD = ROOT / "docs" / "ROAD_TODAY.md"


class GuardTest(unittest.TestCase):
    def test_every_wrong_move_is_refused_and_a_missing_guard_names_its_next(self):
        with self.assertRaises(Refused):
            try_move("push", branch="main")
        with self.assertRaises(Refused):
            try_move("merge", checks_green=False)
        with self.assertRaises(Refused):
            try_move("deploy", branch="app/studio-hello")
        with self.assertRaises(Refused):
            try_move("database", session="work")
        with self.assertRaises(Refused):
            try_move("guard", change=True)
        self.assertEqual(try_move("merge", checks_green=True), "allowed")
        text = ROAD.read_text()
        self.assertLessEqual(len(text.splitlines()), 300)
        self.assertIn("cannot be had", text)
        self.assertIn(CANNOT[0]["next"], text)
        folder = Path("/tmp/studio-guards")
        saved = weekly(folder)
        self.assertEqual(len(saved), 4)
        stored = json.loads((folder / "reports" / "guards" / "refusals.json").read_text())
        self.assertEqual(len(stored["refused"]), 4)
        self.assertEqual(stored["cannot"][0]["name"], "github branch ruleset on main")
        script = ROOT / "tests" / "guards" / "try_wrong_moves.sh"
        self.assertLessEqual(len(script.read_text().splitlines()), 300)
        completed = subprocess.run(["sh", str(script)], capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("direct push to main", completed.stdout)


if __name__ == "__main__":
    unittest.main()
