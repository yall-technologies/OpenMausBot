import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.db.ripple_io import count_edges, pair


class RippleEdgesTest(unittest.TestCase):
    def test_tracker_holds_the_257_council_edges(self):
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            self.assertEqual(count_edges(conn), 257)
            row = pair(conn, 1, 2)
            self.assertIn("Chief of staff", row["effect"])
            self.assertEqual(row["metric"], 50)
            again = connect(Path(raw))
            self.assertEqual(count_edges(again), 257)
            conn.close()
            again.close()


if __name__ == "__main__":
    unittest.main()
