"""Step 10.3: four planted failures get tool, process, recall and prompt."""

import json
import tempfile
import unittest
from pathlib import Path

from orchestrator.replay import ReplayRefused, fingerprint, run
from orchestrator.root_cause import classify
from plants import NOW, connect, plant

ROOT = Path(__file__).resolve().parents[1]


def _lines(path: Path) -> int:
    return len(path.read_text().splitlines())


class RootCauseTest(unittest.TestCase):
    def test_replay_and_root_cause_files_are_one_job(self):
        replay = ROOT / "orchestrator" / "replay.py"
        cause = ROOT / "orchestrator" / "root_cause.py"
        self.assertLessEqual(_lines(replay), 300)
        self.assertLessEqual(_lines(cause), 300)
        self.assertIn("throwaway worktree", replay.read_text().splitlines()[0])
        self.assertIn("first root-cause test", cause.read_text().splitlines()[0])

    def test_four_planted_failures_are_tagged_with_evidence_and_a_cap(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            plant(conn, directory, "toolcase", text="broken tool", signature="timeout", skipped=True)
            plant(conn, directory, "proccase", text="skipped the gate step", signature="assertion failed", skipped=True)
            plant(
                conn, directory, "recallcase", text="hidden memory row was not returned",
                signature="assertion failed", memory="memhidden", pass_if="memory",
            )
            plant(
                conn, directory, "promptcase", text="brief dropped the owners numbers",
                signature="assertion failed", pass_if="owner_words",
            )
            for ref in ("toolcase", "proccase", "recallcase", "promptcase"):
                classify(conn, ref, night=True, now=NOW)
            rows = {
                row["failure_ref"]: row
                for row in conn.execute("SELECT failure_ref, tag, method, evidence_json FROM root_causes")
            }
            self.assertEqual(
                [rows[ref]["tag"] for ref in ("toolcase", "proccase", "recallcase", "promptcase")],
                ["tool", "process", "recall", "prompt"],
            )
            for ref, row in rows.items():
                evidence = json.loads(row["evidence_json"])
                self.assertIn("replay_ids", evidence)
                self.assertTrue(evidence["changed"])
                self.assertTrue(evidence["before"])
                self.assertTrue(evidence["after"])
                self.assertLessEqual(
                    conn.execute("SELECT COUNT(*) FROM replays WHERE failure_ref = ?", (ref,)).fetchone()[0],
                    3,
                )
            self.assertEqual(json.loads(rows["toolcase"]["evidence_json"])["tests_ran"], ["tool"])
            self.assertEqual(rows["recallcase"]["method"], "replay")
            self.assertEqual(rows["promptcase"]["method"], "replay")
            outcome = conn.execute("SELECT outcome FROM recall_log WHERE id = 'recallcaserecall'").fetchone()[0]
            self.assertEqual(outcome, "miss")
            conn.close()

    def test_fourth_replay_is_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            conn = connect(directory)
            tree = plant(conn, directory, "capcase", text="cap", signature="assertion failed", pass_if="owner_words")
            before = fingerprint(tree)
            for _ in range(3):
                run(conn, "capcase", tree, {"compiled_from": "owner_words"}, night=True, local_audit=False, now=NOW)
                (tree / "brief.json").write_text((tree / "brief.json").read_text().replace(
                    '"compiled_from": "owner_words"', '"compiled_from": ""'
                ))
            with self.assertRaises(ReplayRefused):
                run(conn, "capcase", tree, {"compiled_from": "owner_words"}, night=True, local_audit=False, now=NOW)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM replays WHERE failure_ref = 'capcase'").fetchone()[0], 3)
            self.assertEqual(fingerprint(tree), before)
            conn.close()


if __name__ == "__main__":
    unittest.main()
