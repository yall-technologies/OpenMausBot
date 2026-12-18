"""Soul files stay under the size cap, and two of them carry the rewritten perspectives."""

import unittest
from pathlib import Path

from orchestrator.skills import all_enabled, skill_entries

ROOT = Path(__file__).resolve().parents[1]
SOULS = ROOT / "control" / "souls"


class SoulTest(unittest.TestCase):
    def test_every_soul_is_under_the_cap_and_two_are_rewritten(self):
        files = sorted(SOULS.glob("*.md"))
        self.assertGreaterEqual(len(files), 13)
        for path in files:
            self.assertLess(path.stat().st_size, 24000, path.name)
            self.assertLess(path.stat().st_size, 23500, path.name)
            self.assertLessEqual(len(path.read_text().splitlines()), 300, path.name)
        for name in ("ceo.md", "engineering.md"):
            text = (SOULS / name).read_text()
            self.assertIn("rewritten", text)
            self.assertIn("builds the case", text)
            self.assertIn("tries to break it", text)
            self.assertIn("receiving end", text)
        entries = skill_entries((ROOT / "control" / "studio-team.yaml").read_text())
        self.assertTrue(all_enabled(entries))


if __name__ == "__main__":
    unittest.main()
