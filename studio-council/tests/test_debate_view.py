import sqlite3
import unittest
from pathlib import Path

from orchestrator.db.insert_debate import insert_effect, insert_positions
from orchestrator.seat_table import accept, seat_lenses

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019d_desks_terms.sql"


class DebateViewTest(unittest.TestCase):
    def test_one_row_per_council_and_both_positions_are_stored(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM v_debate_effect").fetchone()[0], 13)
        insert_effect(conn, "e1", "design", "screen", 1, 1, 0)
        changed = conn.execute("SELECT changed FROM v_debate_effect WHERE council = 'design'").fetchone()[0]
        self.assertEqual(changed, 1)
        insert_positions(conn, "t1", "design", "A", "ship the screen", "hold the screen")
        row = conn.execute("SELECT stage1_position, stage3_position FROM debate_positions").fetchone()
        self.assertEqual(row, ("ship the screen", "hold the screen"))
        with self.assertRaises(ValueError):
            accept("glm-5.4", "glm-5.4")
        for _ in range(1000):
            seated = seat_lenses({"deepseek-v4.1-flash:1214": 80, "glm-5.4": 10, "hy4": 70, "kimi-k3.1-pro": 70}, 60)
            self.assertNotIn("glm-5.4", seated)


if __name__ == "__main__":
    unittest.main()
