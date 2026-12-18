"""studio-team.yaml matches the headless team-file schema and B3.4."""

import unittest
from pathlib import Path

from orchestrator.skills import all_enabled, skill_entries
from orchestrator.team_file import COUNCILS, HANDS, TEAM_FILE, load, problems

ROOT = Path(__file__).resolve().parents[1]


class TeamFileTest(unittest.TestCase):
    def test_file_matches_the_headless_schema(self):
        doc = load(TEAM_FILE)
        self.assertEqual(problems(doc, TEAM_FILE.parent), [])
        self.assertEqual([bot["name"] for bot in doc["bots"]], list(COUNCILS) + list(HANDS))
        self.assertEqual(len(doc["bots"]), 16)
        for bot in doc["bots"]:
            self.assertIsInstance(bot["soul"], dict)
            self.assertTrue(str(bot["soul"]["file"]).endswith(f"{bot['name']}.md"))
            self.assertIn("allow", bot["tools"])
            self.assertIn("deny", bot["tools"])
        entries = skill_entries(TEAM_FILE.read_text())
        self.assertTrue(all_enabled(entries))
        self.assertEqual(len(entries), 16)
        self.assertTrue((ROOT / "control" / "team_brief.md").is_file())
        self.assertTrue((ROOT / "control" / "routines" / "weekly_upkeep.md").is_file())


if __name__ == "__main__":
    unittest.main()
