"""The 16 souls are role-specific and under the size cap."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOULS = ROOT / "control" / "souls"
NAMES = (
    "ceo", "office", "product", "design", "architect", "engineering", "qa-release",
    "ai-council", "growth", "money", "legal-safety", "ops-support", "inspector",
    "eng-exec", "qa-exec", "ops-exec",
)


class SoulTest(unittest.TestCase):
    def test_sixteen_distinct_souls_under_the_cap(self):
        files = sorted(path.stem for path in SOULS.glob("*.md"))
        self.assertEqual(files, sorted(NAMES))
        texts = []
        for name in NAMES:
            text = (SOULS / f"{name}.md").read_text()
            self.assertGreaterEqual(len(text.splitlines()), 28, name)
            self.assertLess(len(text.encode()), 23500, name)
            self.assertLessEqual(len(text.splitlines()), 300, name)
            texts.append(text)
        self.assertEqual(len(set(texts)), 16)
        self.assertIn("builds the case", (SOULS / "ceo.md").read_text())
        self.assertIn("tries to break it", (SOULS / "engineering.md").read_text())
        self.assertIn("receiving end", (SOULS / "engineering.md").read_text())
        release = (SOULS / "qa-release.md").read_text().lower()
        self.assertIn("reliability", release)
        self.assertIn("error budget", release)
        ops = (SOULS / "ops-support.md").read_text().lower()
        self.assertIn("customer desk", ops)
        self.assertIn("key", ops)
        hands = [(SOULS / f"{name}.md").read_text() for name in ("eng-exec", "qa-exec", "ops-exec")]
        for text in hands:
            self.assertIn("do not decide scope", text.lower())
        self.assertEqual(len(set(hands)), 3)


if __name__ == "__main__":
    unittest.main()
