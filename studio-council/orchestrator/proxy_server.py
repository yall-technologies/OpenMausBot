"""The council proxy's HTTP server on loopback."""

import hmac
import json
import queue
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.cloud_seats import MODELS, key_source, missing_model_keys
from orchestrator.proxy_http import chat_completion, models_payload, ollama_complete, refusal
from orchestrator.upstream import Upstream, UpstreamError

MAX_BODY = 20_000_000
KEEPALIVE = 15


def error_body(status: int, message: str) -> dict:
    return {"error": {"message": message, "type": "studio_error", "code": status}}


def failure(exc: Exception, log) -> tuple[int, dict]:
    if isinstance(exc, PermissionError):
        return 400, error_body(400, "the request holds a secret and was not sent")
    if isinstance(exc, UpstreamError):
        status = exc.status if 400 <= exc.status < 600 else 502
        return status, error_body(status, log.clean(str(exc)))
    return 500, error_body(500, log.clean(f"council turn failed: {type(exc).__name__}: {exc}")[:300])


def chunk(turn: str, model: str, delta: dict, finish: str | None = None, usage: dict | None = None) -> bytes:
    body = {"id": turn, "object": "chat.completion.chunk", "created": int(time.time()), "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
    if usage:
        body["usage"] = usage
    return f"data: {json.dumps(body)}\n\n".encode()


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        return

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            env = self.server.env
            missing = missing_model_keys(env)
            sources = {model: key_source(model, env) or "missing" for model in MODELS}
            self._json(200, {"ok": not missing, "service": "council-proxy", "missing": missing, "keys": sources})
            return
        if path != "/v1/models":
            self._json(404, error_body(404, "not found"))
            return
        if self._allowed():
            self._json(200, models_payload())

    def do_POST(self) -> None:
        if self.path.split("?", 1)[0] != "/v1/chat/completions":
            self._json(404, error_body(404, "not found"))
            return
        if not self._allowed():
            return
        try:
            length = int(self.headers.get("content-length") or 0)
            if length > MAX_BODY:
                self._json(413, error_body(413, "request too large"))
                return
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, error_body(400, "the body is not JSON"))
            return
        if not isinstance(body, dict):
            self._json(400, error_body(400, "the body is not an object"))
            return
        refused = refusal(body, self.server.env)
        if refused:
            status, payload = refused
            self._json(status, {**payload, **error_body(status, payload["error"])})
            return
        model = str(body["model"])
        if not model.startswith("council-"):
            self._hands(model, body)
            return
        # MausBot's openai-compat driver names a turn id only on a real turn; its background writing jobs carry none.
        if self.headers.get("x-studio-client") == "mausbot" and not self.headers.get("x-studio-turn"):
            self.server.log.line(event="helper.declined", model=model)
            self._json(422, error_body(422, "the council answers conversation turns only"))
            return
        if body.get("stream"):
            self._stream(model, body)
            return
        status, payload = self._turn(body, None)
        self._json(status, payload)

    def _allowed(self) -> bool:
        key = self.server.env.get("STUDIO_PROXY_KEY", "").strip()
        if not key:
            return True
        sent = self.headers.get("authorization") or ""
        if hmac.compare_digest(sent.encode(), f"Bearer {key}".encode()):
            return True
        self._json(401, error_body(401, "wrong proxy key"))
        return False

    def _turn(self, body: dict, progress) -> tuple[int, dict]:
        upstream, log = self.server.upstream, self.server.log

        def complete(call: dict, env: dict[str, str], hands: bool):
            return ollama_complete(call, env, hands, post=lambda _url, request, _key: upstream.complete(call["model"], request))

        try:
            return chat_completion(body, env=self.server.env, complete=complete, store=log,
                                   thread_id=self.headers.get("x-studio-thread"), progress=progress)
        except Exception as exc:
            return failure(exc, log)

    def _stream(self, model: str, body: dict) -> None:
        events: queue.Queue = queue.Queue()

        def work() -> None:
            events.put(("done", self._turn(body, lambda text: events.put(("progress", text)))))

        threading.Thread(target=work, daemon=True).start()
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close")
        self.end_headers()
        self.close_connection = True
        turn = f"chatcmpl-{int(time.time() * 1000)}"
        try:
            self._write(chunk(turn, model, {"role": "assistant", "content": ""}))
            while True:
                try:
                    kind, value = events.get(timeout=KEEPALIVE)
                except queue.Empty:
                    self._write(b": keepalive\n\n")
                    continue
                if kind == "progress":
                    self._write(chunk(turn, model, {"reasoning_content": value}))
                    continue
                status, payload = value
                if status != 200:
                    self._write(f"data: {json.dumps(payload)}\n\n".encode())
                    return
                text = payload["choices"][0]["message"]["content"]
                self._write(chunk(payload["id"], model, {"content": text}))
                self._write(chunk(payload["id"], model, {}, "stop", payload.get("usage")))
                self._write(b"data: [DONE]\n\n")
                return
        except (BrokenPipeError, ConnectionResetError):
            self.server.log.line(event="client.left", model=model)

    def _hands(self, model: str, body: dict) -> None:
        upstream, log = self.server.upstream, self.server.log
        request = dict(body)
        request.pop("chat_template_kwargs", None)
        started = [False]

        def relay() -> None:
            with upstream.open(model, request, hands=True) as response:
                self.send_response(response.status)
                self.send_header("content-type", response.headers.get("content-type") or "application/json")
                self.send_header("connection", "close")
                self.end_headers()
                self.close_connection = True
                started[0] = True
                while piece := response.read1(65536):
                    self._write(piece)

        try:
            upstream.queue.run(relay)
        except (BrokenPipeError, ConnectionResetError):
            log.outbound(model, request, "client left")
        except Exception as exc:
            status, payload = failure(exc, log)
            log.outbound(model, request, f"http {status}")
            log.line(event="hands.failed", model=model, status=status)
            if not started[0]:
                self._json(status, payload)
        else:
            log.outbound(model, request, "ok")
            log.line(event="hands.done", model=model)

    def _write(self, raw: bytes) -> None:
        self.wfile.write(raw)
        self.wfile.flush()

    def _json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        if status >= 400:
            self.send_header("connection", "close")
            self.close_connection = True
        self.end_headers()
        self.wfile.write(raw)


def make_server(env: dict[str, str], log, port: int = 8010, slots: int = 3, pause: float = 1.0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), ProxyHandler)
    server.daemon_threads = True
    server.env = env
    server.log = log
    server.upstream = Upstream(env, slots=slots, pause=pause, log=log.outbound)
    return server
