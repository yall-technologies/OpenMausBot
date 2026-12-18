import sqlite3
import unittest
from pathlib import Path

from orchestrator.desk import councils, desk_call, desk_model, file_council_result, prepare, start_turn, track
from orchestrator.progress_watch import desk_answers

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019d_desks_terms.sql"
ANSWERS = {"done": "no", "looping": "no", "moving": "yes", "next_who": "qa-release", "tell_them": "the gate failed"}


class DeskTest(unittest.TestCase):
    def test_each_council_starts_from_its_rows_and_the_watch_reads_the_five(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        conn.execute("INSERT INTO plan_nodes (id, title) VALUES ('n1', 'Gate')")
        self.assertEqual(len(councils()), 13)
        team = Path(__file__).resolve().parents[1].joinpath("control", "studio-team.yaml").read_text()
        self.assertNotIn("name: desk", team)
        souls = Path(__file__).resolve().parents[1] / "control" / "souls"
        self.assertFalse(any(path.name.startswith("desk") for path in souls.glob("*.md")))
        for council in councils():
            conn.execute(
                "INSERT INTO desk_ledger (council, node_id, kind, body, updated_at) VALUES (?, 'n1', 'task', ?, '2026-12-18T00:00:00Z')",
                (council, f"{council} open"),
            )
            state = start_turn(conn, council)
            self.assertEqual(state["open_work"], [{"node_id": "n1", "body": f"{council} open"}])
            track(conn, council, "n1", ANSWERS, "2026-12-18T00:01:00Z")
            self.assertEqual(desk_answers(conn, council)[0]["next_who"], "qa-release")
        names = {row[1] for row in conn.execute("PRAGMA table_info(desk_ledger)")}
        self.assertTrue({"council", "node_id", "kind", "body", "updated_at"} <= names)
        pk = [row[1] for row in conn.execute("PRAGMA table_info(desk_ledger)") if row[5]]
        self.assertEqual(pk, ["council", "node_id", "kind"])
        packed = prepare({"task": "fix the gate", "evidence": ["log-1"]})
        self.assertEqual(packed["evidence"], ["log-1"])
        file_council_result(conn, "engineering", {"decision": "heal", "promise": "rerun", "lesson": "sig", "next_owner": "qa-release"})
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM desk_filings WHERE council = 'engineering'").fetchone()[0], 4)
        with self.assertRaises(PermissionError):
            desk_call("deploy")
        cell = [{"model": "glm-5.4", "passed": 40, "n": 50}, {"model": "minimax-m3.1-flash", "passed": 30, "n": 50}]
        self.assertEqual(desk_model(cell, rule="bar"), "glm-5.4")
        self.assertEqual(desk_model(cell, rule="offline"), "qwen3-8b")


if __name__ == "__main__":
    unittest.main()
