import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

WRAPPER = Path(__file__).resolve().parents[1] / "bin" / "omb"


class OmbWrapperTest(unittest.TestCase):
    def test_wrapper_runs_pnpm_omb_in_omb_dir(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            bindir = root / "bin"
            bindir.mkdir()
            marker = root / "called.txt"
            pnpm = bindir / "pnpm"
            pnpm.write_text(
                "#!/bin/sh\n"
                f"pwd > {marker}\n"
                "printf '%s\\n' \"$@\" >> "
                f"{marker}\n"
            )
            pnpm.chmod(pnpm.stat().st_mode | stat.S_IEXEC)
            omb_dir = root / "app"
            omb_dir.mkdir()
            env = dict(os.environ)
            env["PATH"] = f"{bindir}:{env.get('PATH', '')}"
            env["OMB_DIR"] = str(omb_dir)
            result = subprocess.run([str(WRAPPER), "doctor", "--json"], check=False, env=env, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = marker.read_text().splitlines()
            self.assertEqual(Path(lines[0]).resolve(), omb_dir.resolve())
            self.assertEqual(lines[1:], ["--silent", "omb", "doctor", "--json"])


if __name__ == "__main__":
    unittest.main()
