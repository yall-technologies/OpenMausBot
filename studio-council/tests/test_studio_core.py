import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.paths import horse_and_worktrees

MIGRATION = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0001_studio_core.sql"

EXPECTED = {
    "project_sheet": [
        "workspace", "goal", "users_roles", "done_when", "using", "fixed_rules_json",
        "owner_wishes", "money_limits", "release_rule", "proof_accounts_json", "switched_off_json",
    ],
    "journey_grid": ["workspace", "journey", "role", "principle", "grade", "proof_ref"],
    "decision_log": [
        "id", "question", "options_json", "seats_for", "seats_against", "chain", "decision",
        "reasons_for_no", "owner_seat", "can_undo", "governs", "logged_at", "logged_after_work",
    ],
    "approvals": ["id", "change", "owner_words_or_link", "at", "backup", "undo_tried"],
    "attorney_list": ["question", "cited_rule", "item", "answer", "at"],
    "guards": ["name", "where_set", "state", "last_wrong_move_test", "result"],
    "duplicates": ["copy_path", "should_use", "status"],
    "reviews": [
        "id", "milestone", "attempt", "reviewer", "worker", "verdict", "seat", "reasons_json", "created_at",
    ],
    "checks": [
        "id", "milestone", "kind", "raised_by", "claim", "test_file", "command", "sha256",
        "seen_red_at", "ever_failed_on_build", "last_result",
    ],
    "gate_runs": [
        "id", "milestone", "attempt", "command", "exit_code", "output_path",
        "failure_signature", "diff_sha256", "commit_sha", "created_at",
    ],
    "organizational_memory": [
        "id", "kind", "title", "body", "workspace", "role", "task_kind", "source_ref", "trust",
        "embedding", "embedding_model", "embedding_dim", "uses", "last_used", "created_at",
    ],
    "v_items": ["id", "kind", "text", "status", "workspace", "workspace_state"],
}


def columns(conn: sqlite3.Connection, name: str) -> list[str]:
    return [row[1] for row in conn.execute(f"PRAGMA table_info({name})")]


class StudioCoreTest(unittest.TestCase):
    def test_open_step_0_2_tables_have_the_named_columns(self):
        with tempfile.TemporaryDirectory() as raw:
            db = Path(raw) / "tracker.db"
            conn = sqlite3.connect(db)
            conn.executescript(MIGRATION.read_text())
            for name, expected in EXPECTED.items():
                self.assertEqual(columns(conn, name), expected, name)
            conn.close()

    def test_paths_come_from_the_env_file(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "paths.env"
            path.write_text("HORSEGPT_DIR=/tmp/one-clone\nWORKTREES_DIR=/tmp/worktrees\n")
            self.assertEqual(horse_and_worktrees(path), ("/tmp/one-clone", "/tmp/worktrees"))
            path.write_text("HORSEGPT_DIR=/tmp/one-clone\n")
            with self.assertRaises(KeyError):
                horse_and_worktrees(path)


if __name__ == "__main__":
    unittest.main()
