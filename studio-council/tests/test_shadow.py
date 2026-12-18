"""Shadow: fifty messages stay off the live file, and a loss never reaches trial."""

import tempfile
import unittest
from pathlib import Path

from plants import NOW, connect
from test_improve import _studio
from orchestrator.db import improve_io as io
from orchestrator.db import mining_io
from orchestrator.db import shadow_runs as shadow_table
from orchestrator.doctor import facts
from orchestrator.fix_files import unified_diff
from orchestrator.improve import ProposalRefused, merge, shadow
from orchestrator.playbook import PlaybookRefused, rewrite
from orchestrator.reflective import propose_for_role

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
            self.assertEqual(len(shadow_table.rows_for(conn, improvement)), 50)
            self.assertFalse(shadow_table.shadow_won(conn, improvement))
            with self.assertRaises(ProposalRefused) as caught:
                merge(conn, improvement, root, now=NOW, reviewer="inspector", decision="approve")
            self.assertIn("shadow has not been won", str(caught.exception))
            self.assertEqual(conn.execute("SELECT status FROM improvements").fetchone()[0], "proposed")
            conn.close()

    def test_twenty_failures_propose_a_prompt_and_skip_the_held_out_case(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _studio(directory)
            conn = connect(directory)
            secret = "HELDSECRET-UNIQUE"
            lines = []
            for index in range(20):
                case_id = f"opt{index:02d}"
                relative = f"evals/cases/engineering/{case_id}.yaml"
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"description: plain {index}\n")
                io.insert_case(conn, case_id=case_id, born_from="born", role="engineering", file=relative, sha256=case_id, held_out=0, now=NOW)
                lines.append(f"{case_id} fail")
            held = root / "evals" / "cases" / "engineering" / "optheld.yaml"
            held.write_text(f"description: {secret}\n")
            io.insert_case(conn, case_id="optheld", born_from="born", role="engineering", file="evals/cases/engineering/optheld.yaml", sha256="held", held_out=1, now=NOW)
            lines.append("optheld fail")
            log = root / "runs" / "failed.txt"
            log.parent.mkdir()
            log.write_text("\n".join(lines) + "\n")
            io.insert_run(conn, suite="fast", git_sha="uncommitted", passed=0, total=21, output_path=str(log), now=NOW)
            made = propose_for_role(conn, root, "engineering", NOW)
            self.assertIsNotNone(made)
            self.assertEqual(len(made["opened"]), 20)
            self.assertNotIn(secret, made["prompt"])
            self.assertTrue(all("optheld" not in path for path in made["opened"]))
            self.assertNotIn(secret, (root / "control" / "diffs" / "optengineering.diff").read_text())
            conn.close()

    def test_a_playbook_rewrite_that_drops_an_item_is_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            mining_io.insert_playbook(conn, {
                "signature": "gate-down", "detect": "the gate failed",
                "fix_steps": '["keep the log", "write the case"]',
                "root_cause": "process", "standard_change": "add_step",
            })
            with self.assertRaises(PlaybookRefused):
                rewrite(conn, "gate-down", ["keep the log"], NOW)
            rewrite(conn, "gate-down", ["keep the log", "write the case", "note the quote"], NOW)
            self.assertIn("note the quote", conn.execute("SELECT fix_steps FROM playbooks").fetchone()[0])
            conn.close()

    def test_doctor_prints_the_installed_tuner_and_exporter(self):
        import subprocess
        completed = subprocess.run(
            ["python3", str(Path(__file__).resolve().parents[1] / "bin" / "doctor")],
            capture_output=True, text=True, check=True,
        )
        live = facts()
        for key, value in live.items():
            self.assertIn(f"{key} {value}", completed.stdout)


if __name__ == "__main__":
    unittest.main()
