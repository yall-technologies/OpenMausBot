"""Plan B through the brake API. One failure stays on A. Two identical failures switch with no escalation row."""

import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from orchestrator.http_api import serve


def post(base, payload):
    request = urllib.request.Request(
        base + "/v1/brakes",
        data=json.dumps(payload).encode(),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read().decode())


class PlanBHttpTest(unittest.TestCase):
    def test_stuck_plan_a_moves_to_plan_b_with_zero_escalations(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            httpd = serve(root / "tracker.db", root)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{httpd.server_address[1]}"
            try:
                body = {"milestone": "m1", "workspace": "barn", "signature": "same-test", "has_plan_b": True}
                first = post(base, body)
                self.assertEqual(first["plan"], "A")
                self.assertEqual(first["escalations"], 0)
                second = post(base, body)
                self.assertEqual(second["plan"], "B")
                self.assertEqual(second["escalations"], 0)
                self.assertEqual(second["attempt"], 0)
                side = sqlite3.connect(httpd.app["db"])
                plan, escalations = side.execute("SELECT plan, escalations FROM brake_state").fetchone()
                messages = side.execute("SELECT count(*) FROM escalations").fetchone()[0]
                side.close()
                self.assertEqual(plan, "B")
                self.assertEqual(escalations, 0)
                self.assertEqual(messages, 0)
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=2)
                httpd.app["conn"].close()


if __name__ == "__main__":
    unittest.main()
