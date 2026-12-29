"""A local OpenAI-compatible stand-in for the four cloud models."""

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def answer(body: dict, object_to: bool) -> str:
    prompt = body["messages"][-1]["content"]
    found = re.search(r"Stage (\d)\. ([^\n]*)", prompt)
    if not found:
        return f"hands saw {prompt}"
    stage = found.group(1)
    if stage == "1":
        return json.dumps({"claims": ["c"], "evidence": ["e"], "position": f"draft from {found.group(2)}", "confidence": 0.6})
    if stage == "2":
        objections = [{"target": "X", "point": "the rollout has no undo", "check": "read the plan"}] if object_to else []
        return json.dumps({"objections": objections, "ranking": ["Y", "X"]})
    if stage == "3":
        return json.dumps({"claims": ["c"], "evidence": ["e"], "position": "revised draft", "refuted": []})
    asked = next(message["content"] for message in body["messages"] if message["role"] == "user")
    return json.dumps({"ruling": f"Council answer to: {asked}", "reasons": ["the drafts support it"], "dissent": []})


class FakeUpstream:
    def __init__(self, object_to: bool = False, delay: float = 0.0, status: int = 200):
        self.requests: list[dict] = []
        self.object_to = object_to
        self.delay = delay
        self.status = status
        self.active = 0
        self.peak = 0
        self.lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                return

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["content-length"])))
                with outer.lock:
                    outer.requests.append({"body": body, "auth": self.headers.get("authorization")})
                    outer.active += 1
                    outer.peak = max(outer.peak, outer.active)
                try:
                    time.sleep(outer.delay)
                    if outer.status != 200:
                        raw = json.dumps({"error": {"message": f"refused {self.headers.get('authorization')}"}}).encode()
                        self._send(outer.status, "application/json", raw)
                    elif body.get("stream"):
                        raw = b'data: {"choices":[{"index":0,"delta":{"content":"relayed"}}]}\n\ndata: [DONE]\n\n'
                        self._send(200, "text/event-stream", raw)
                    else:
                        reply = {"choices": [{"index": 0, "message": {"role": "assistant", "content": answer(body, outer.object_to)}, "finish_reason": "stop"}],
                                 "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
                        self._send(200, "application/json", json.dumps(reply).encode())
                finally:
                    with outer.lock:
                        outer.active -= 1

            def _send(self, status, kind, raw):
                self.send_response(status)
                self.send_header("content-type", kind)
                self.send_header("content-length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/v1/chat/completions"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def upstream_env(url: str) -> dict[str, str]:
    from orchestrator.cloud_seats import KEY_ENV, URL_ENV
    env = {name: f"secret-{name.lower()}-value" for name in KEY_ENV.values()}
    env.update({name: url for name in URL_ENV.values()})
    return env
