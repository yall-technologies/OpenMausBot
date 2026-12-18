"""Shadow: fifty messages stay off the live file, and a loss never reaches trial."""

import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from test_improve import _studio
from orchestrator.db import improve_io as io
from orchestrator.fix_files import unified_diff
from orchestrator.improve import ProposalRefused, merge, shadow

CASE = "evals/cases/engineering/shadow.yaml"


class ShadowTest(unittest.TestCase):
    def test_fifty_messages_leave_the_live_file_and_a_loss_never_reaches_trial(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            live = root / "control" / "prompts" / "gate.txt"
            live.write_text("KEYWORD\n")
            before = live.read_bytes()
            stamp = live.stat().st_mtime_ns
            diff = unified_diff("control/prompts/gate.txt", "KEYWORD\n", "other\n")
            (root / "control" / "diffs").mkdir()
            (root / "control" / "diffs" / "shadow.diff").write_text(diff)
            (root / CASE).parent.mkdir(parents=True)
            (root / CASE).write_text("description: shadow\n")
            conn = connect(directory)
            io.insert_case(
                conn, case_id="shadowcase", born_from="born", role="engineering",
                file=CASE, sha256="abc", held_out=0, now=NOW,
            )
            red = io.insert_run(conn, suite="fast", git_sha="uncommitted", passed=0, total=1, output_path="red", now=NOW)
            green = io.insert_run(conn, suite="fast", git_sha="uncommitted", passed=1, total=1, output_path="green", now=NOW)
            improvement = io.insert_improvement(conn, {
                "kind": "prompt", "target_path": "control/prompts/gate.txt",
                "diff_path": "control/diffs/shadow.diff", "case_id": "shadowcase", "proposer": "engineering",
                "run_before": red,
            })
            io.set_run_after(conn, improvement, green)
            messages = [{"id": f"m{index:02d}", "keyword": "KEYWORD"} for index in range(50)]
            watched = shadow(conn, improvement, root, messages, now=NOW)
            self.assertEqual(watched["delivered"], 0)
            self.assertEqual(watched["won"], 0)
            self.assertEqual(live.read_bytes(), before)
            self.assertEqual(live.stat().st_mtime_ns, stamp)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM shadow_runs").fetchone()[0], 50)
            with self.assertRaises(ProposalRefused) as caught:
                merge(conn, improvement, root, now=NOW, reviewer="inspector", decision="approve")
            self.assertIn("shadow has not been won", str(caught.exception))
            self.assertEqual(conn.execute("SELECT status FROM improvements").fetchone()[0], "proposed")
            conn.close()


if __name__ == "__main__":
    unittest.main()
