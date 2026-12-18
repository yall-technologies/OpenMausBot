"""The fourth escalation is cannot_build, and the unconfigured council is not called."""

import json
import sqlite3
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from orchestrator.db.escalation_io import insert_escalation
from orchestrator.db.tx import open_db
from orchestrator.http_api import serve


class EscalationHttpTest(unittest.TestCase):
    def test_fourth_escalation_skips_the_model_and_messages_once(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            db = root / "tracker.db"
            httpd = serve(db, root)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{httpd.server_address[1]}"
            try:
                seed = open_db(db)
                for _ in range(3):
                    insert_escalation(seed, "barn", "m1", "continue", "2026-12-18T00:00:00Z")
                seed.close()
                request = urllib.request.Request(
                    base + "/v1/escalations",
                    data=json.dumps({
                        "workspace": "barn",
                        "milestone": "m1",
                        "verdict": "continue",
                        "playbook": {"signature": "council-json"},
                    }).encode(),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request) as response:
                    body = json.loads(response.read().decode())
                self.assertEqual(response.status, 200)
                self.assertEqual(body["verdict"], "cannot_build")
                self.assertEqual(body["model_calls"], 0)
                self.assertEqual(body["owner_message_rows"], 1)
                with urllib.request.urlopen(request) as response:
                    again = json.loads(response.read().decode())
                self.assertEqual(again["owner_messages"], 0)
                side = sqlite3.connect(db)
                self.assertEqual(side.execute("SELECT count(*) FROM owner_messages").fetchone()[0], 1)
                self.assertEqual(side.execute("SELECT verdict FROM escalations ORDER BY rowid DESC LIMIT 1").fetchone()[0], "cannot_build")
                seed = open_db(db)
                for index in range(6):
                    insert_escalation(seed, "yard", f"m{index}", "continue", "2026-12-18T00:00:00Z")
                seed.close()
                yard = urllib.request.Request(
                    base + "/v1/escalations",
                    data=json.dumps({
                        "workspace": "yard",
                        "milestone": "m9",
                        "verdict": "continue",
                        "playbook": {"signature": "council-json"},
                    }).encode(),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(yard) as response:
                    seventh = json.loads(response.read().decode())
                self.assertEqual(seventh["verdict"], "cannot_build")
                self.assertEqual(seventh["model_calls"], 0)
                self.assertEqual(side.execute("SELECT count(*) FROM owner_messages WHERE workspace = 'yard'").fetchone()[0], 1)
                side.close()
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=2)
                httpd.app["conn"].close()


if __name__ == "__main__":
    unittest.main()
