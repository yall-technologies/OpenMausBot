"""The operator page is Mission Control and does not bake a demo idea into the HTML."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui" / "studio.html").read_text()
JS = (ROOT / "ui" / "studio.js").read_text()


class StudioPageTest(unittest.TestCase):
    def test_page_loads_panels_from_the_api(self):
        self.assertIn("Mission Control", HTML)
        self.assertIn("/v1/mission", JS)
        self.assertIn("/v1/team", JS)
        self.assertIn('data-testid="ideas"', HTML)
        self.assertIn('data-testid="compile"', HTML)
        banned = (
            "barn supply",
            "Six tasks",
            "A, B, C, then F",
            "I want a barn",
            "council-json",
            "rows already stored",
            "the brief on screen",
            "the source field",
            "A cited row that contradicts",
        )
        for phrase in banned:
            self.assertNotIn(phrase, HTML)
            self.assertNotIn(phrase, JS)


if __name__ == "__main__":
    unittest.main()
