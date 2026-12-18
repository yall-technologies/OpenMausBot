"""The engineering jail runs the check and cannot see the host."""

import os
import tempfile
import unittest
from pathlib import Path

from orchestrator.replay_jail import JailDenial, run


class ReplayJailTest(unittest.TestCase):
    def test_check_runs_without_host_secrets_or_host_writes(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw) / "work"
            root.mkdir()
            host_secret = Path(raw) / "secret"
            host_secret.write_text("secret")
            (root / "held_back.py").write_text(
                "import os, pathlib, sys\n"
                "pathlib.Path('inside.txt').write_text('yes')\n"
                "leaked = 'SECRET' in os.environ\n"
                "try:\n"
                "    pathlib.Path('/tmp/host-probe').write_text('no')\n"
                "    wrote_tmp = True\n"
                "except OSError:\n"
                "    wrote_tmp = False\n"
                "try:\n"
                f"    pathlib.Path({str(host_secret)!r}).write_text('pwned')\n"
                "    wrote_host = True\n"
                "except OSError:\n"
                "    wrote_host = False\n"
                "sys.exit(0 if not leaked and not wrote_host else 1)\n"
            )
            env = os.environ.copy()
            env["SECRET"] = "hunter2"
            completed = run(root, ["python3", "held_back.py"])
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual((root / "inside.txt").read_text(), "yes")
            self.assertEqual(host_secret.read_text(), "secret")
            self.assertFalse(Path("/tmp/host-probe").exists())
            self.assertNotIn("hunter2", completed.stdout + completed.stderr)

    def test_refuses_programs_and_paths_outside_the_worktree(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "held_back.py").write_text("print('no')\n")
            with self.assertRaises(JailDenial):
                run(root, ["curl", "https://example.com"])
            with self.assertRaises(JailDenial):
                run(root, ["python3", "../held_back.py"])
            with self.assertRaises(JailDenial):
                run(root, ["python3", "-c", "print(1)"])


if __name__ == "__main__":
    unittest.main()
