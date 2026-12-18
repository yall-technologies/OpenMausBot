"""Closing with add_step writes the next procedure version and the auditor names a skip."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from orchestrator.db.procedure_io import insert_procedure, latest_procedure
from orchestrator.db.tx import open_db
from orchestrator.escalation import Council
from orchestrator.http_api import prepare
from orchestrator.procedure_learn import auditor_miss, probation_flag
from orchestrator.serve_brakes import apply_escalation


class Called(Council):
    def __init__(self):
        self.calls = 0

    def review(self, evidence):
        self.calls += 1
        return "reviewed"


class ProcedureTest(unittest.TestCase):
    def test_add_step_is_stored_and_a_skip_is_named(self):
        with tempfile.TemporaryDirectory() as raw:
            db = Path(raw) / "tracker.db"
            conn = open_db(db)
            prepare(conn)
            insert_procedure(conn, "screen", 2, ["reuse", "test"], "2026-12-18T00:00:00Z")
            council = Called()
            result = apply_escalation(conn, {
                "workspace": "barn",
                "milestone": "m1",
                "verdict": "continue",
                "playbook": {
                    "signature": "file-length",
                    "standard_change": "add_step",
                    "kind": "screen",
                    "step": "write the undo file",
                },
            }, council=council)
            self.assertEqual(council.calls, 1)
            self.assertEqual(result["procedure_version"], 3)
            self.assertIn("write the undo file", result["procedure_steps"])
            stored = latest_procedure(conn, "screen")
            self.assertEqual(stored["version"], 3)
            self.assertEqual(auditor_miss(stored, ["reuse", "test"]), "write the undo file")
            self.assertTrue(probation_flag([0, 0, 0, 0, 0], [2, 2, 2, 2, 2]))
            self.assertFalse(probation_flag([1, 1, 1, 1, 1], [0, 0, 0, 0, 0]))
            side = sqlite3.connect(db)
            self.assertEqual(side.execute("SELECT count(*) FROM procedures WHERE kind = 'screen'").fetchone()[0], 2)
            side.close()
            conn.close()


if __name__ == "__main__":
    unittest.main()
