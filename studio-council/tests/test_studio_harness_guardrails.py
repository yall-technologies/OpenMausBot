import shutil
import tempfile
import unittest
from pathlib import Path

from orchestrator.check_runner import run_gate
from orchestrator.harness_guardrails import scan

ROOT = Path(__file__).resolve().parents[1]


def _codes(root: Path) -> set[str]:
    return {item.code for item in run_gate(root)}


class HarnessGuardrailTest(unittest.TestCase):
    def test_the_studio_tree_passes_the_gate(self):
        self.assertEqual(scan(ROOT), [])
        self.assertEqual(run_gate(ROOT), [])

    def test_each_planted_defect_fails_and_a_clean_copy_does_not(self):
        with tempfile.TemporaryDirectory() as raw:
            clean = Path(raw) / "clean"
            _clean_copy(clean)
            self.assertEqual(_codes(clean), set())
            (clean / "orchestrator" / "db" / "kept.py").write_text('def read(conn):\n    return conn.execute("SELECT 1")\n')
            self.assertEqual(_codes(clean), set())
            planted = {
                "thin-shell": lambda root: (root / "orchestrator" / "toy.py").write_text("def run():\n    # TODO later\n    return 1\n"),
                "team-schema": lambda root: (root / "control" / "studio-team.yaml").write_text("version: 1\nbots: []\n"),
                "soul-boilerplate": lambda root: (root / "control" / "souls" / "office.md").write_text((root / "control" / "souls" / "ceo.md").read_text()),
                "noop-check": lambda root: (root / "control" / "loops.json").write_text('[{"command": "echo ok"}]\n'),
                "fixture-ui": lambda root: _write(root / "ui" / "home.html", "<p>lorem ipsum</p>\n"),
                "sql-outside-db": lambda root: (root / "orchestrator" / "leak.py").write_text('def read(conn):\n    conn.execute("SELECT * FROM events")\n'),
            }
            for code, plant in planted.items():
                with self.subTest(code=code):
                    tree = Path(raw) / code
                    _clean_copy(tree)
                    plant(tree)
                    self.assertIn(code, _codes(tree))

    def test_pass_only_unimplemented_and_placeholder_modules_fail(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            _clean_copy(root)
            (root / "bin" / "empty_job.py").write_text("def run():\n    pass\n")
            self.assertIn("thin-shell", _codes(root))
            (root / "bin" / "empty_job.py").write_text("def run():\n    raise NotImplementedError\n")
            self.assertIn("thin-shell", _codes(root))
            (root / "bin" / "empty_job.py").write_text("def run():\n    return 'placeholder'\n")
            self.assertIn("thin-shell", _codes(root))
            (root / "control" / "souls" / "design.md").write_text("# design\n\nToo short to be a soul.\n")
            self.assertIn("soul-boilerplate", _codes(root))


def _clean_copy(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "orchestrator").mkdir(parents=True)
    (dest / "orchestrator" / "db").mkdir()
    (dest / "bin").mkdir()
    (dest / "orchestrator" / "work.py").write_text("def run():\n    return 1\n")
    (dest / "bin" / "tool.py").write_text("def main():\n    return 0\n")
    shutil.copytree(ROOT / "control", dest / "control")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


if __name__ == "__main__":
    unittest.main()
