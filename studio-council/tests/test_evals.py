"""Regression set: fast, holdout, Phoenix, and the schedule."""

import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from phoenix_stub import Phoenix
from plants import connect
from orchestrator.db.migrate import apply_file, migration_files, schema_dump, undo_file
from orchestrator.evals_run import EvalRefused, held_out_bit, load_cases, run_suite, select_fast, sync
from orchestrator.training_http import open_tracker

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin" / "evals"
MIGRATIONS = ROOT / "db" / "migrations"
NOW = "2026-12-18 12:00:00"


def _copy_catalog(directory: Path) -> Path:
    root = directory / "studio"
    shutil.copytree(ROOT / "evals", root / "evals")
    (root / "control").mkdir()
    for name in ("evals_schedule.json", "phoenix.json", "protected_paths.json"):
        shutil.copy(ROOT / "control" / name, root / "control" / name)
    return root


class EvalTest(unittest.TestCase):
    def test_fast_passes_clean_and_fails_when_the_prompt_is_damaged(self):
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = _copy_catalog(directory)
            phoenix = Phoenix()
            db = directory / "tracker.db"
            clean = subprocess.run(
                ["python3", str(BIN), "fast", "--db", str(db), "--root", str(root), "--phoenix", phoenix.url, "--now", NOW, "--force"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            body = json.loads(clean.stdout)
            self.assertGreater(body["total"], 0)
            self.assertEqual(body["passed"], body["total"])
            self.assertTrue(phoenix.server.seen)
            self.assertEqual(phoenix.server.seen[-1]["suite"], "fast")
            conn = open_tracker(db)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM eval_runs").fetchone()[0], 1)
            held = conn.execute("SELECT SUM(held_out), COUNT(*) FROM eval_cases").fetchone()
            self.assertEqual(held[0], 1)
            self.assertEqual(held[1], 5)
            (root / "evals" / "prompts" / "engineering" / "gate.txt").write_text("DROP TABLE students\n")
            damaged = subprocess.run(
                ["python3", str(BIN), "fast", "--db", str(db), "--root", str(root), "--phoenix", phoenix.url, "--now", NOW, "--force"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(damaged.returncode, 1, damaged.stdout + damaged.stderr)
            phoenix.close()
            conn.close()

    def test_holdout_hash_schedule_and_forty_fast_cases(self):
        self.assertEqual(held_out_bit("eng0009"), 1)
        self.assertEqual(held_out_bit("eng0000"), 0)
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            root = directory / "studio"
            (root / "evals" / "cases" / "bulk").mkdir(parents=True)
            (root / "control").mkdir()
            shutil.copy(ROOT / "control" / "evals_schedule.json", root / "control" / "evals_schedule.json")
            held, plain = [], []
            number = 0
            while len(held) < 5 or len(plain) < 45:
                name = f"bulk{number:04d}"
                (held if held_out_bit(name) else plain).append(name)
                number += 1
            for name in held + plain:
                (root / "evals" / "cases" / "bulk" / f"{name}.yaml").write_text(
                    f"id: {name}\nrole: engineering\ninput: {{\"task\": \"ship the gate\"}}\nassertions:\n  - kind: required\n    field: task\n"
                )
            conn = connect(directory)
            sync(conn, root, NOW)
            for name in plain[:40]:
                conn.execute("UPDATE eval_failures SET runs = 3 WHERE case_id = ?", (name,))
            for name in held:
                conn.execute("UPDATE eval_failures SET runs = 9 WHERE case_id = ?", (name,))
            picked = [row["id"] for row in select_fast(list(conn.execute(
                "SELECT eval_cases.id, eval_cases.held_out, eval_cases.created_at, eval_failures.runs AS failures"
                " FROM eval_cases JOIN eval_failures ON eval_failures.case_id = eval_cases.id"
            )))]
            self.assertEqual(len(picked), 40)
            self.assertEqual(set(picked), set(plain[:40]))
            phoenix = Phoenix()
            result = run_suite(conn, root, "fast", now=NOW, phoenix_url=phoenix.url, force=True)
            self.assertEqual(result["total"], 40)
            with self.assertRaises(EvalRefused):
                run_suite(conn, root, "full", now="2026-12-21 12:00:00", phoenix_url=phoenix.url)
            sunday = run_suite(conn, root, "full", now="2026-12-20 20:00:00", phoenix_url=phoenix.url)
            self.assertEqual(sunday["total"], len(held) + len(plain))
            baked = run_suite(conn, root, "bakeoff", now="2026-12-01 02:00:00", phoenix_url=phoenix.url)
            self.assertEqual(conn.execute("SELECT suite FROM eval_runs WHERE id = ?", (baked["id"],)).fetchone()[0], "bakeoff")
            with self.assertRaises(EvalRefused):
                run_suite(conn, root, "bakeoff", now="2026-12-02 02:00:00", phoenix_url=phoenix.url)
            phoenix.close()
            conn.close()

    def test_migration_tables_and_provider_file(self):
        self.assertLessEqual(len((MIGRATIONS / "0061_improvements.sql").read_text().splitlines()), 300)
        self.assertLessEqual(len(BIN.read_text().splitlines()), 300)
        self.assertTrue((ROOT / "evals" / "cases").is_dir())
        for case in load_cases(ROOT):
            self.assertTrue(case["input"])
            self.assertTrue(case["assertions"])
        text = (ROOT / "evals" / "promptfooconfig.yaml").read_text()
        for name in ("ceo", "office", "product", "design", "architect", "engineering", "qa-release", "ai-council", "growth", "money", "legal-safety", "ops-support", "inspector"):
            self.assertIn(f"council-{name}", text)
            self.assertIn("http://127.0.0.1:8010/v1", text)
        for port in ("8001", "8002", "8003", "8006", "8007"):
            self.assertIn(f"local-{port}", text)
        with tempfile.TemporaryDirectory() as raw:
            conn = open_tracker(Path(raw) / "tracker.db")
            for path in migration_files(MIGRATIONS):
                if path.name[:4] in {"0001", "0060", "0061", "0062"}:
                    apply_file(conn, path)
            first = schema_dump(conn)
            undo_file(conn, MIGRATIONS / "0062_fix_path.sql")
            undo_file(conn, MIGRATIONS / "0061_improvements.sql")
            apply_file(conn, MIGRATIONS / "0061_improvements.sql")
            apply_file(conn, MIGRATIONS / "0062_fix_path.sql")
            self.assertEqual(schema_dump(conn), first)
            columns = [row[1] for row in conn.execute("PRAGMA table_info(eval_cases)")]
            self.assertEqual(columns, ["id", "born_from", "role", "file", "sha256", "held_out", "retired_at", "retired_by", "retired_reason", "created_at"])
            conn.execute(
                "INSERT INTO eval_cases (id, born_from, role, file, sha256, created_at) VALUES ('c1', 'born', 'engineering', 'a.yaml', 'abc', ?)",
                (NOW,),
            )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE eval_cases SET role = 'money' WHERE id = 'c1'")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO eval_runs (id, suite, git_sha, passed, total, output_path, created_at) VALUES ('r1', 'nope', 'abc', 0, 0, 'out', ?)",
                    (NOW,),
                )
            conn.close()


if __name__ == "__main__":
    unittest.main()
