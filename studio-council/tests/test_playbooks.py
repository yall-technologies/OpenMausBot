"""Playbook lookup is what the gate endpoint puts at the top of a heal."""

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from orchestrator.http_api import serve
from orchestrator.paths import ROOT
from orchestrator.playbooks import close_escalation, heal_brief, load_playbooks


class PlaybookTest(unittest.TestCase):
    def test_seeded_signature_leads_the_heal_and_close_needs_a_row(self):
        books = load_playbooks(ROOT / "db" / "seeds" / "playbooks.csv")
        self.assertGreaterEqual(len(books), 10)
        self.assertIn("re-ask once with the validator error", heal_brief("council-json", books)[0])
        with self.assertRaises(ValueError):
            close_escalation("continue", None)
        close_escalation("continue", books[1])
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            httpd = serve(root / "tracker.db", root)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{httpd.server_address[1]}"
            try:
                request = urllib.request.Request(
                    base + "/v1/brakes",
                    data=json.dumps({
                        "milestone": "m1",
                        "workspace": "barn",
                        "signature": "council-json",
                    }).encode(),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request) as response:
                    body = json.loads(response.read().decode())
                self.assertEqual(body["action"], "heal")
                self.assertTrue(body["heal_brief"][0].startswith("re-ask once"))
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=2)
                httpd.app["conn"].close()


if __name__ == "__main__":
    unittest.main()
