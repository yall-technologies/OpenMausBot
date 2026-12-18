#!/usr/bin/env python3
"""Council proxy on 127.0.0.1:8010. One OpenMausBot call, four seat keys."""

import json
import os
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orchestrator.proxy_http import chat_completion, models_payload, ollama_complete


def load_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip())


def post(url: str, body: dict, key: str) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"authorization": f"Bearer {key}", "content-type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.split("?", 1)[0] != "/v1/models":
            self.send_error(404)
            return
        self._json(200, models_payload())

    def do_POST(self) -> None:
        if self.path.split("?", 1)[0] != "/v1/chat/completions":
            self.send_error(404)
            return
        length = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")

        def complete(call: dict, env: dict[str, str], hands: bool) -> str:
            if call["seat"] == "grounding":
                return "grounded"
            return ollama_complete(call, env, hands, post=post)

        status, payload = chat_completion(body, env=dict(os.environ), complete=complete)
        self._json(status, payload)

    def _json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, fmt: str, *args) -> None:
        return


if __name__ == "__main__":
    load_env(ROOT / ".env")
    ThreadingHTTPServer(("127.0.0.1", 8010), Handler).serve_forever()
