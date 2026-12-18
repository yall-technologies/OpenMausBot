"""Probe measures context size and JSON schema, then the brief uses the note."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.brief_examples import ENGINEERING, OWNER_B46
from orchestrator.cloud_seats import MODELS
from tests.live_http import Running

LIMITS = {
    "deepseek-v4.1-flash:1214": (20, True),
    "kimi-k3.1-pro": (40, True),
    "minimax-m3.1-flash": (12, False),
    "glm-5.4": (24, True),
}


class ProbeHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length).decode())
        limit, schema_ok = LIMITS[payload["model"]]
        words = payload["messages"][-1]["content"].split()
        if len(words) > limit:
            self.send_response(400)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if payload.get("response_format") and not schema_ok:
            raw = b"not json at all"
        elif payload.get("response_format"):
            raw = json.dumps({"choices": [{"message": {"content": "{\"answer\":\"ok\"}"}}]}).encode()
        else:
            raw = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class ModelNotesTest(unittest.TestCase):
    def setUp(self):
        self.probe = ThreadingHTTPServer(("127.0.0.1", 0), ProbeHandler)
        self.thread = threading.Thread(target=self.probe.serve_forever, daemon=True)
        self.thread.start()
        self.api = Running()

    def tearDown(self):
        self.probe.shutdown()
        self.probe.server_close()
        self.thread.join(timeout=2)
        self.api.close()

    def test_every_model_is_measured_and_a_drifting_model_repeats_instructions(self):
        base = f"http://127.0.0.1:{self.probe.server_address[1]}"
        status, body = self.api.post("/v1/models/probe", {"base_url": base, "out": "model_notes.json"})
        self.assertEqual(status, 200, body)
        notes = json.loads((self.api.root / "model_notes.json").read_text())
        for model in MODELS:
            self.assertIn(model, notes)
            self.assertEqual(notes[model]["context_tokens"], LIMITS[model][0])
            self.assertEqual(notes[model]["json_schema"], LIMITS[model][1])
        self.assertEqual(notes["minimax-m3.1-flash"]["instructions"], "after")
        status, compiled = self.api.post("/v1/briefs", {
            "owner_text": OWNER_B46,
            "milestone": "m-notes",
            "worktree": "demo",
            "model": "minimax-m3.1-flash",
            "model_notes": notes,
            "briefs": [ENGINEERING],
        })
        self.assertEqual(status, 200, compiled)
        text = (self.api.root / "demo" / "_studio" / "briefs" / "m-notes-engineering.md").read_text()
        self.assertIn("Instructions again", text)
        self.assertIn("Filled example", text)
        status, remote = self.api.post("/v1/models/probe", {"base_url": "https://example.com"})
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
