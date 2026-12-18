"""The three green blockers, a kept trial, and a second revert to Andy."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from phoenix_stub import Phoenix
from plants import NOW, connect
from test_improve import CHECK, _git, _studio
from orchestrator.db import improve_io as io
from orchestrator.db.insert_workspace import insert_workspace
from orchestrator.evals_run import held_out_bit
from orchestrator.improve import advance, propose
from orchestrator.improve_settle import settle

ROOT = Path(__file__).resolve().parents[1]


def _ids():
    plain, held = [], []
    number = 0
    while len(plain) < 4 or len(held) < 2:
        name = f"fin{number:04d}"
        (held if held_out_bit(name) else plain).append(name)
        number += 1
    return plain, held


def _case(case_id: str, script: str) -> str:
    return (
        f"description: {case_id}\nvars:\n  input: '{{\"task\": \"ship the gate\"}}'\nassert:\n"
        f"  - type: python\n    value: file://{script}\n"
    )


def _breaker(case_id: str) -> str:
    return (
        f"description: {case_id}\nprompt: control/prompts/gate.txt\nvars:\n"
        "  input: '{\"task\": \"ship the gate\"}'\nassert:\n"
        "  - type: not-contains\n    value: BROKEN\n"
    )


class ImproveFinishTest(unittest.TestCase):
    def test_each_green_failure_blocks_the_proposal(self):
        plain, held = _ids()
        with tempfile.TemporaryDirectory() as raw:
            phoenix = Phoenix()
            root = _studio(Path(raw))
            (root / "check_fix.py").write_text(CHECK.replace("run the named checks", "FIXED"))
            conn = connect(Path(raw))
            blocked = self._advance(conn, root, phoenix, plain[0], "nope\n", [])
            self.assertEqual(blocked["blockers"], ["new case failed"])
            conn.close()
            phoenix.close()
        with tempfile.TemporaryDirectory() as raw:
            phoenix = Phoenix()
            root = _studio(Path(raw))
            (root / "check_fix.py").write_text(CHECK.replace("run the named checks", "FIXED"))
            for case_id in plain[1:3]:
                (root / "evals" / "cases" / "engineering").mkdir(parents=True, exist_ok=True)
                (root / "evals" / "cases" / "engineering" / f"{case_id}.yaml").write_text(_breaker(case_id))
            conn = connect(Path(raw))
            blocked = self._advance(conn, root, phoenix, plain[3], "FIXED\nBROKEN\n", [])
            self.assertIn("fast dropped", blocked["blockers"])
            self.assertNotIn("new case failed", blocked["blockers"])
            conn.close()
            phoenix.close()
        with tempfile.TemporaryDirectory() as raw:
            phoenix = Phoenix()
            root = _studio(Path(raw))
            (root / "check_fix.py").write_text(CHECK.replace("run the named checks", "FIXED"))
            (root / "evals" / "cases" / "engineering").mkdir(parents=True, exist_ok=True)
            (root / "evals" / "cases" / "engineering" / f"{held[0]}.yaml").write_text(_breaker(held[0]))
            conn = connect(Path(raw))
            blocked = self._advance(conn, root, phoenix, plain[0], "FIXED\nBROKEN\n", [])
            self.assertEqual(blocked["blockers"], ["held_out dropped"])
            conn.close()
            phoenix.close()

    def _advance(self, conn, root, phoenix, case_id, new_text, _extra):
        made = propose(
            conn, root=root, now=NOW, phoenix_url=phoenix.url, kind="tool",
            target_path="control/prompts/gate.txt", new_text=new_text, case_text=_case(case_id, "check_fix.py"),
            case_id=case_id, proposer="engineering", source="night",
        )
        return advance(conn, made["id"], root, now=NOW, phoenix_url=phoenix.url)

    def test_a_trial_that_holds_is_kept_and_its_complaint_is_fixed(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            _git(root)
            subprocess.run(["git", "commit", "--allow-empty", "-m", "trial keep"], cwd=root, check=True, capture_output=True)
            sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
            conn = connect(directory)
            conn.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at) VALUES ('keepcase', 'born', 'engineering', 'keep.yaml', 'abc', ?)",
                (NOW,),
            )
            conn.execute(
                "INSERT INTO complaints (id, first_message_id, words, last_said_at, status) VALUES ('complaint1', 'msg1', 'the gate failed', ?, 'open')",
                (NOW,),
            )
            conn.execute(
                "INSERT INTO improvements (id, complaint_id, kind, target_path, diff_path, case_id, proposer, status, commit_sha, trial_started_at)"
                " VALUES ('keep1', 'complaint1', 'tool', 'control/prompts/gate.txt', 'control/diffs/keep.diff', 'keepcase', 'engineering', 'trial', ?, '2026-12-01 00:00:00')",
                (sha,),
            )
            self._uses(conn, root, "control/prompts/gate.txt")
            self._steady_gates(conn, root)
            conn.commit()
            settled = settle(conn, "keep1", root, now="2026-12-10 00:00:00")
            self.assertEqual(settled["status"], "kept")
            self.assertEqual(conn.execute("SELECT status FROM complaints WHERE id = 'complaint1'").fetchone()[0], "fixed")
            head = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=root, capture_output=True, text=True, check=True)
            self.assertNotIn("Revert", head.stdout)
            conn.close()

    def test_the_second_revert_for_one_cause_goes_to_andy(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            conn.execute(
                "INSERT INTO root_causes (id, failure_kind, failure_ref, tag, method, evidence_json, created_at)"
                " VALUES ('cause-twice', 'gate', 'causetwice', 'model', 'replay',"
                " '{\"replay_ids\":[\"r\"],\"changed\":\"model\",\"before\":\"fail\",\"after\":\"pass\"}', ?)",
                (NOW,),
            )
            for index in (1, 2):
                root = _studio(directory / f"repo{index}")
                _git(root)
                (root / "control" / "prompts" / "gate.txt").write_text(f"trial {index}\n")
                subprocess.run(["git", "add", "control/prompts/gate.txt"], cwd=root, check=True, capture_output=True)
                subprocess.run(["git", "commit", "-m", f"trial {index}"], cwd=root, check=True, capture_output=True)
                sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
                conn.execute(
                    "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at) VALUES (?, 'born', 'engineering', ?, 'abc', ?)",
                    (f"case{index}", f"case{index}.yaml", NOW),
                )
                conn.execute(
                    "INSERT INTO improvements (id, root_cause_id, kind, target_path, diff_path, case_id, proposer, status, commit_sha, trial_started_at)"
                    " VALUES (?, 'cause-twice', 'tool', 'control/prompts/gate.txt', 'control/diffs/x.diff', ?, 'engineering', 'trial', ?, '2026-12-01 00:00:00')",
                    (f"rev{index}", f"case{index}", sha),
                )
                self._uses(conn, root, "control/prompts/gate.txt")
                subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
                subprocess.run(["git", "commit", "-m", "uses"], cwd=root, check=True, capture_output=True)
            self._drop_gates(conn, directory / "repo1")
            conn.commit()
            first = settle(conn, "rev1", directory / "repo1" / "studio", now="2026-12-10 00:00:00")
            self.assertEqual(first["status"], "reverted")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM escalations").fetchone()[0], 0)
            second = settle(conn, "rev2", directory / "repo2" / "studio", now="2026-12-10 00:00:00")
            self.assertEqual(second["status"], "reverted")
            self.assertEqual(conn.execute("SELECT kind FROM escalations").fetchone()[0], "andy")
            conn.close()

    def _uses(self, conn, root: Path, target: str) -> None:
        for index in range(5):
            path = root / "evals" / "runs" / f"use{index}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(target + "\n")
            io.insert_run(conn, suite="fast", git_sha="uncommitted", passed=1, total=1, output_path=str(path), now="2026-12-05 00:00:00")

    def _steady_gates(self, conn, root: Path) -> None:
        insert_workspace(conn, "rates", "Rates", "numbers", str(root / "rates"), "branch-rates", NOW)
        conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('ratems', 'rates', 1, 'rates')")
        for index in range(10):
            for day, prefix in (("2026-11-20 00:00:00", "b"), ("2026-12-05 00:00:00", "a")):
                conn.execute(
                    "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at)"
                    " VALUES (?, 'ratems', 1, 'check', 0, 'out', ?)",
                    (f"{prefix}{index}", day),
                )

    def _drop_gates(self, conn, directory: Path) -> None:
        insert_workspace(conn, "drop", "Drop", "numbers", str(directory / "drop"), "branch-drop", NOW)
        conn.execute("INSERT INTO milestones (id, workspace, seq, title) VALUES ('dropms', 'drop', 1, 'drop')")
        for index in range(10):
            conn.execute(
                "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at)"
                " VALUES (?, 'dropms', 1, 'check', 0, 'out', '2026-11-20 00:00:00')",
                (f"db{index}",),
            )
            conn.execute(
                "INSERT INTO gate_runs (id, milestone, attempt, command, exit_code, output_path, created_at)"
                " VALUES (?, 'dropms', 1, 'check', 1, 'out', '2026-12-05 00:00:00')",
                (f"da{index}",),
            )


if __name__ == "__main__":
    unittest.main()
