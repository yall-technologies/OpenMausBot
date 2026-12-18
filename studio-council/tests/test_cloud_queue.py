import sqlite3
import threading
import unittest
from pathlib import Path

from orchestrator.cloud_queue import CloudQueue, band_order, hands_call, scrub

SQL = Path(__file__).resolve().parents[1] / "db" / "migrations" / "0019c_track1_core.sql"


class CloudQueueTest(unittest.TestCase):
    def test_twelve_wants_stay_within_three_slots(self):
        queue = CloudQueue(3)
        hold = threading.Event()
        started = []

        def work():
            started.append(threading.get_ident())
            hold.wait(1)
            return "ok"

        threads = [threading.Thread(target=lambda: queue.run(work)) for _ in range(12)]
        for thread in threads:
            thread.start()
        deadline = threading.Event()
        for _ in range(20):
            if queue.max_in_flight >= 3:
                break
            deadline.wait(0.05)
        self.assertLessEqual(queue.max_in_flight, 3)
        hold.set()
        for thread in threads:
            thread.join(2)
        self.assertEqual(queue.rejected, 0)
        self.assertEqual(len(started), 12)
        ordered = band_order([
            {"band": "other", "at": "1", "id": "d"},
            {"band": "owner_wait", "at": "2", "id": "a"},
            {"band": "plan", "at": "1", "id": "c"},
            {"band": "hands_blocked", "at": "1", "id": "b"},
        ])
        self.assertEqual([item["id"] for item in ordered], ["a", "b", "c", "d"])

    def test_secret_is_refused_and_the_router_pick_is_the_model_used(self):
        with self.assertRaises(PermissionError):
            scrub("token sk-planted-secret-value", ["sk-planted-secret-value"])
        conn = sqlite3.connect(":memory:")
        conn.executescript(SQL.read_text())
        cell = [
            {"model": "glm-5.4", "passed": 40, "n": 50},
            {"model": "minimax-m3.1-flash", "passed": 30, "n": 50},
        ]
        sent = hands_call(conn, cell, "build the gate", [])
        self.assertEqual(sent["used"], sent["model"])
        self.assertEqual(sent["model"], "glm-5.4")
        row = conn.execute("SELECT payload_hash, size, model, result FROM outbound_log").fetchone()
        self.assertEqual(row[2], "glm-5.4")
        self.assertEqual(row[3], "sent")
        self.assertGreater(row[1], 0)
        self.assertTrue(row[0])


if __name__ == "__main__":
    unittest.main()
