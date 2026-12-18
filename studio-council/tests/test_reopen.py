import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.reopen import reopen


class ReopenTest(unittest.TestCase):
    def test_reopen_keeps_one_row_and_the_tag(self):
        with tempfile.TemporaryDirectory() as raw:
            repo = Path(raw)
            env = dict(os.environ)
            env.update({"GIT_AUTHOR_NAME": "Studio", "GIT_AUTHOR_EMAIL": "studio@example.com", "GIT_COMMITTER_NAME": "Studio", "GIT_COMMITTER_EMAIL": "studio@example.com"})
            subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
            (repo / "readme.txt").write_text("one")
            subprocess.run(["git", "-C", str(repo), "add", "readme.txt"], check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "one"], check=True, env=env)
            result = reopen(repo, "studiohello", "item1", 1)
            self.assertEqual(result["rows"], 1)
            self.assertEqual(result["path"], str(repo))
            tags = subprocess.run(["git", "-C", str(repo), "tag"], check=True, capture_output=True, text=True).stdout
            self.assertIn("done/studiohello/item1", tags)
            with self.assertRaises(ValueError):
                reopen(repo, "studiohello", "item2", 2)


if __name__ == "__main__":
    unittest.main()
