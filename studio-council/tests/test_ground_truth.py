#!/usr/bin/env python3
"""Step 0.2 checker. Exits 0 only when paths.env is complete and one HorseGPT clone is recorded."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("OMB_DIR", "HORSEGPT_DIR", "CONTROL_DIR", "ORCHESTRATOR_DIR", "TRACKER")


def load_env(path: Path) -> dict[str, str]:
    env = {}
    if not path.is_file():
        return env
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip()
    return env


def horse_clones(search_root: Path) -> list[Path]:
    found = []
    if not search_root.is_dir():
        return found
    for git_dir in search_root.rglob(".git"):
        if not git_dir.is_dir():
            continue
        repo = git_dir.parent
        try:
            origin = subprocess.run(
                ["git", "-C", str(repo), "remote", "get-url", "origin"],
                check=False,
                capture_output=True,
                text=True,
            ).stdout.strip()
        except OSError:
            continue
        if "yall-technologies/horsegpt" in origin:
            found.append(repo)
    return found


def problems(env: dict[str, str], search_root: Path) -> list[str]:
    errors = [f"missing {key}" for key in REQUIRED if not env.get(key)]
    for key in ("OMB_DIR", "HORSEGPT_DIR", "CONTROL_DIR", "ORCHESTRATOR_DIR", "TRACKER"):
        value = env.get(key)
        if value and not Path(value).exists():
            errors.append(f"absent {key}")
    clones = horse_clones(search_root)
    if len(clones) != 1:
        errors.append(f"horsegpt clones {len(clones)}")
    recorded = env.get("HORSEGPT_DIR")
    if len(clones) == 1 and recorded and Path(recorded).resolve() != clones[0].resolve():
        errors.append("recorded clone is not the one found")
    return errors


def main() -> int:
    env = load_env(ROOT / "control" / "paths.env")
    search = Path(env.get("SEARCH_ROOT") or Path.home())
    found = problems(env, search)
    if found:
        print("\n".join(found))
        return 1
    print("ground truth ok")
    return 0


class GroundTruthTest(unittest.TestCase):
    def test_a_missing_path_fails_and_one_clone_passes(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            omb = root / "omb"
            control = root / "control"
            orch = root / "orch"
            tracker = root / "tracker.db"
            horse = root / "horsegpt"
            for path in (omb, control, orch, horse):
                path.mkdir()
            tracker.write_text("")
            subprocess.run(["git", "init", "-q", str(horse)], check=True)
            subprocess.run(
                ["git", "-C", str(horse), "remote", "add", "origin", "https://github.com/yall-technologies/horsegpt.git"],
                check=True,
            )
            env = {
                "OMB_DIR": str(omb),
                "HORSEGPT_DIR": str(horse),
                "CONTROL_DIR": str(control),
                "ORCHESTRATOR_DIR": str(orch),
                "TRACKER": str(tracker),
            }
            self.assertEqual(problems(env, root), [])
            broken = dict(env)
            broken["TRACKER"] = str(root / "missing.db")
            self.assertIn("absent TRACKER", problems(broken, root))
            second = root / "other"
            second.mkdir()
            subprocess.run(["git", "init", "-q", str(second)], check=True)
            subprocess.run(
                ["git", "-C", str(second), "remote", "add", "origin", "https://github.com/yall-technologies/horsegpt.git"],
                check=True,
            )
            self.assertIn("horsegpt clones 2", problems(env, root))

    def test_ground_truth_file_is_one_short_record(self):
        text = (ROOT / "docs" / "GROUND_TRUTH.md").read_text().splitlines()
        self.assertLessEqual(len(text), 300)
        self.assertGreater(len(text), 0)
        self.assertIn("Mac-only", "\n".join(text))


if __name__ == "__main__":
    if os.environ.get("GROUND_TRUTH_SELFTEST") == "1":
        raise SystemExit(unittest.main(argv=["test_ground_truth"]))
    raise SystemExit(main())
