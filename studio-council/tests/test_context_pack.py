import sqlite3
import time
import unittest
from pathlib import Path

from orchestrator.context_pack import allow_model_call, build

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0017_grounding.sql"


class ContextPackTest(unittest.TestCase):
    def test_pack_limits_and_a_reply_cannot_precede_its_pack(self):
        started = time.perf_counter()
        pack = build([f"m{i}" for i in range(40)], ["other"], [f"r{i}" for i in range(5)])
        self.assertLess(time.perf_counter() - started, 1)
        self.assertEqual(len([entry for entry in pack["entries"] if entry.startswith("m")]), 30)
        self.assertEqual(pack["entries"][-5:], [f"r{i}" for i in range(5)])
        self.assertLessEqual(pack["tokens"], 2000)
        with self.assertRaises(PermissionError):
            allow_model_call(None)
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        conn.execute(
            "INSERT INTO context_packs (id, message_id, bot, built_at, entry_ids, tokens) VALUES ('p', 'm', 'ceo', '2026-12-18T00:01:00Z', 'e0', 1)"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO grounding_log (id, pack_id, replied_at) VALUES ('g', 'p', '2026-12-18T00:00:00Z')"
            )


if __name__ == "__main__":
    unittest.main()
