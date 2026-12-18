import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from ui.mission_control import render
from orchestrator.rules_registry import holds, rows
from orchestrator.rule_provenance import seed_texts
from simulation.council_designs import DESIGNS, TURNS as DESIGN_TURNS, run as designs
from simulation.council_turn import TURNS as TURN_TURNS, run as turns

ROOT = Path(__file__).resolve().parents[1]
PNPM = """#!/bin/sh
printf '%s\\n' "$@" > "$PNPM_ARGS"
if [ "$1" = "--silent" ] && [ "$2" = "omb" ] && [ "$3" = "doctor" ] && [ "$4" = "--json" ]; then
  printf '%s\\n' '{"ok":true}'
  exit 0
fi
exit 4
"""


class FinalCloudTest(unittest.TestCase):
    def test_the_wrapper_the_note_and_the_registry(self):
        omb = ROOT / "bin" / "omb"
        self.assertTrue(os.access(omb, os.X_OK))
        text = omb.read_text()
        self.assertIn('cd "${OMB_DIR:-$HOME/Desktop/AI/06_Projects/01_OpenMausBot}"', text)
        self.assertIn('exec pnpm --silent omb "$@"', text)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            home = root / "maus"
            home.mkdir()
            bindir = root / "bin"
            bindir.mkdir()
            pnpm = bindir / "pnpm"
            pnpm.write_text(PNPM)
            pnpm.chmod(pnpm.stat().st_mode | stat.S_IEXEC)
            args = root / "args.txt"
            env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}", "OMB_DIR": str(home), "PNPM_ARGS": str(args)}
            done = subprocess.run([str(omb), "doctor", "--json"], capture_output=True, text=True, env=env)
            self.assertEqual(done.returncode, 0)
            self.assertEqual(json.loads(done.stdout), {"ok": True})
            self.assertEqual(args.read_text().splitlines(), ["--silent", "omb", "doctor", "--json"])
            env["OMB_DIR"] = str(root / "missing")
            refused = subprocess.run([str(omb), "doctor", "--json"], capture_output=True, text=True, env=env)
            self.assertNotEqual(refused.returncode, 0)
        prd = (ROOT / "docs" / "STUDIO_PRD.md").read_text()
        section = prd.split("## B20.", 1)[1].split("## B21.", 1)[0]
        self.assertIn("show_widget", section)
        self.assertIn("pin_widget", section)
        self.assertIn("show_html", section)
        self.assertIn("only for what a widget cannot draw", section)
        self.assertNotIn("three different things", prd)
        self.assertIn("archive row S-11", section)
        studio = Path(tempfile.mkdtemp())
        day = studio / "reports" / "daily"
        day.mkdir(parents=True)
        (day / "2026-12-18.json").write_text(json.dumps({"nine": {"health": 1}}))
        html = render(studio, "2026-12-18 08:00:00")
        self.assertIn("PostHog numbers are thin until outside users arrive", html)
        self.assertIn("The browser run and the Owner's words carry the loop", html)
        self.assertIn("NO REPORT", render(studio, "2026-12-19 08:00:00"))
        self.assertEqual(rows(), tuple(seed_texts()))
        self.assertTrue(holds("Security"))
        self.assertFalse(holds("a cap nobody stated"))
        with self.assertRaises(ValueError):
            holds("  ")

    def test_the_design_and_turn_simulations_run_their_full_counts(self):
        board = designs()
        self.assertEqual(set(board), set(DESIGNS))
        for row in board.values():
            self.assertEqual(row["turns"], DESIGN_TURNS)
        order = sorted(board, key=lambda name: board[name]["full_per_100"])
        self.assertEqual(order[-1], "five stages changed")
        self.assertLess(board["vote of three"]["full_per_100"], board["one model alone"]["full_per_100"])
        self.assertLess(board["five stages first"]["full_per_100"], board["karpathy"]["full_per_100"])
        result = turns()
        for case in result.values():
            self.assertEqual(case["old"]["turns"], TURN_TURNS)
            self.assertEqual(case["new"]["turns"], TURN_TURNS)
            self.assertLess(case["new"]["lost"], case["old"]["lost"])
        self.assertLess(result["base"]["new"]["lost"], result["json heavy"]["new"]["lost"])


if __name__ == "__main__":
    unittest.main()
