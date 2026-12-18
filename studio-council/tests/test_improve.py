"""Fix path: red, green, shadow, trial, and a real git revert."""

import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from phoenix_stub import Phoenix
from plants import connect
from orchestrator.db import improve_io as io
from orchestrator.improve import ProposalRefused, _protected, advance, inspector_packet, merge, propose, shadow
from orchestrator.improve_settle import settle

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin" / "improve"
NOW = "2026-12-18 12:00:00"
CHECK = "import pathlib, sys\ntext = pathlib.Path('control/prompts/gate.txt').read_text()\nsys.exit(0 if 'run the named checks' in text else 1)\n"
CASE = """id: casefix1
role: engineering
born_from: failure-1
input: {"task": "ship the gate"}
assertions:
  - kind: command
    argv: ["python3", "check_fix.py"]
"""


def _studio(directory: Path) -> Path:
    root = directory / "studio"
    (root / "control" / "prompts").mkdir(parents=True)
    (root / "control" / "prompts" / "gate.txt").write_text("old prompt\n")
    (root / "check_fix.py").write_text(CHECK)
    for name in ("protected_paths.json", "evals_schedule.json", "phoenix.json"):
        shutil.copy(ROOT / "control" / name, root / "control" / name)
    return root


def _git(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "studio@example.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Studio"], cwd=root, check=True)
    subprocess.run(["git", "add", "control/prompts/gate.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=root, check=True, capture_output=True)


class ImproveTest(unittest.TestCase):
    def test_red_green_shadow_trial_and_revert(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            _git(root)
            conn = connect(directory)
            phoenix = Phoenix()
            conn.execute(
                "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at)"
                " VALUES ('cause1', 'gate', 'cause1ref', 'prompt', 'replay',"
                " '{\"replay_ids\":[\"r\"],\"changed\":\"prompt\",\"before\":\"fail\",\"after\":\"pass\",\"results\":{\"tool\":false,\"process\":false,\"unmeasured\":false,\"recall\":false,\"spec\":false,\"prompt\":false}}', ?)",
                (NOW,),
            )
            passing = (
                "id: already\nrole: engineering\ninput: {\"task\": \"ship the gate\"}\n"
                "assertions:\n  - kind: required\n    field: task\n"
            )
            with self.assertRaises(ProposalRefused):
                propose(
                    conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="prompt", target_path="control/prompts/gate.txt",
                    new_text="old prompt\n", case_text=passing, case_id="already", proposer="engineering", source="root_causes",
                    root_cause_id="cause1",
                )
            made = propose(
                conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="prompt", target_path="control/prompts/gate.txt",
                new_text="run the named checks\n", case_text=CASE, case_id="casefix1", proposer="engineering",
                source="root_causes", root_cause_id="cause1",
            )
            self.assertTrue((root / "control" / "diffs" / "casefix1.diff").is_file())
            conn.commit()
            refused = subprocess.run(
                ["python3", str(BIN), "--db", str(directory / "tracker.db"), "--root", str(root), "merge",
                 "--id", made["id"], "--now", NOW, "--reviewer", "inspector", "--decision", "approve"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(refused.returncode, 3, refused.stdout + refused.stderr)
            advanced = advance(conn, made["id"], root, now=NOW, phoenix_url=phoenix.url)
            self.assertEqual(advanced["blockers"], [])
            self.assertEqual(set(advanced["packet"]), {"diff", "failing_case", "scores"})
            with self.assertRaises(ProposalRefused):
                merge(conn, made["id"], root, now=NOW, reviewer="inspector", decision="approve")
            watched = shadow(conn, made["id"], root, [{"keyword": "run the named checks"}], now=NOW)
            self.assertEqual(watched["won"], 1)
            self.assertEqual(watched["delivered"], 0)
            self.assertEqual((root / "control" / "prompts" / "gate.txt").read_text(), "old prompt\n")
            merged = merge(conn, made["id"], root, now=NOW, reviewer="inspector", decision="approve")
            self.assertEqual(merged["status"], "trial")
            self.assertIn("run the named checks", (root / "control" / "prompts" / "gate.txt").read_text())
            log = subprocess.run(["git", "log", "--oneline"], cwd=root, capture_output=True, text=True, check=True)
            self.assertIn("trial", log.stdout)
            with self.assertRaises(ProposalRefused):
                settle(conn, made["id"], root, now=NOW)
            (root / "check_absent.py").write_text(
                "import pathlib, sys\ntext = pathlib.Path('control/prompts/gate.txt').read_text()\n"
                "sys.exit(0 if 'run the named checks' not in text else 1)\n"
            )
            absent = CASE.replace("casefix1", "casefix2").replace("check_fix.py", "check_absent.py")
            second = propose(
                conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="tool", target_path="control/prompts/gate.txt",
                new_text="old prompt\n", case_text=absent, case_id="casefix2", proposer="engineering", source="night",
            )
            advance(conn, second["id"], root, now=NOW, phoenix_url=phoenix.url)
            held = merge(conn, second["id"], root, now=NOW, reviewer="inspector", decision="approve")
            self.assertEqual(held["reason"], "held: one trial per file")
            conn.execute(
                "UPDATE improvements SET uses = 5, trial_started_at = '2026-12-01 00:00:00' WHERE id = ?",
                (made["id"],),
            )
            io.insert_metrics(conn, "engineering", "2026-11-20", 80, 80, 80)
            io.insert_metrics(conn, "engineering", "2026-12-05", 74, 80, 80)
            conn.commit()
            settled = settle(conn, made["id"], root, now="2026-12-10 00:00:00")
            self.assertEqual(settled["status"], "reverted")
            self.assertIn("first_pass dropped 6", settled["reason"])
            head = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=root, capture_output=True, text=True, check=True)
            self.assertIn("Revert", head.stdout)
            self.assertNotIn("run the named checks", (root / "control" / "prompts" / "gate.txt").read_text())
            phoenix.close()
            conn.close()

    def test_table_refuses_the_same_reviewer_and_locks_owner_files(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            conn = connect(directory)
            phoenix = Phoenix()
            for locked in ("standard_v1.md", "guards.py"):
                with self.assertRaises(ProposalRefused):
                    propose(
                        conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="process", target_path=locked,
                        new_text="no\n", case_text=CASE, case_id="locked", proposer="engineering", source="night",
                    )
            (root / "always_fail.py").write_text("import sys\nsys.exit(1)\n")
            touched = propose(
                conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="process", target_path="control/prompts/gate.txt",
                new_text="evals/\n", case_text=(
                    "id: evaltouch\nrole: engineering\ninput: {\"task\": \"ship the gate\"}\nassertions:\n"
                    "  - kind: command\n    argv: [\"python3\", \"always_fail.py\"]\n"
                ), case_id="evaltouch", proposer="engineering", source="local_audit",
            )
            self.assertEqual(
                conn.execute("SELECT held_for FROM improvements WHERE id = ?", (touched["id"],)).fetchone()["held_for"],
                "andy,inspector",
            )
            rules = json.loads((ROOT / "control" / "protected_paths.json").read_text())
            for item in rules["andy_and_inspector"]:
                self.assertIn(item, _protected("control/ok.txt", f"diff touches {item}", rules))
            self.assertFalse((root / "standard_v1.md").exists())
            conn.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at) VALUES ('c1', 'born', 'engineering', 'a.yaml', 'abc', ?)",
                (NOW,),
            )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO improvements (id, kind, target_path, diff_path, case_id, proposer, reviewer, source)"
                    " VALUES ('i1', 'prompt', 'control/a.txt', 'control/a.diff', 'c1', 'engineering', 'engineering', 'night')"
                )
            packet = inspector_packet("diff", "case", "fast 0/1", "fast 1/1")
            self.assertNotIn("argument", packet)
            phoenix.close()
            conn.close()


if __name__ == "__main__":
    unittest.main()
