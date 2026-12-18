import tempfile
import unittest
from pathlib import Path

from plants import connect
from orchestrator.cloud_seats import chair_model, hands_model


class DefaultRoutesTest(unittest.TestCase):
    def test_hands_default_is_deepseek_and_chair_is_kimi(self):
        self.assertEqual(hands_model("engineering"), "deepseek-v4.1-flash:1214")
        self.assertEqual(chair_model("engineering"), "kimi-k3.1-pro")
        self.assertNotEqual(hands_model("engineering"), chair_model("engineering"))
        with tempfile.TemporaryDirectory() as raw:
            conn = connect(Path(raw))
            rows = {
                row["task_kind"]: row["model"]
                for row in conn.execute(
                    "SELECT task_kind, model FROM routes WHERE source = 'default' AND risk = 'default'"
                )
            }
            self.assertEqual(rows["hands"], "deepseek-v4.1-flash:1214")
            self.assertEqual(rows["chair"], "kimi-k3.1-pro")
            conn.close()


if __name__ == "__main__":
    unittest.main()
