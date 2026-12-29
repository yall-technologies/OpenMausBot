"""Serve Mission Control on loopback from the studio's tracker.db."""

import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from orchestrator.db import mission_io
from orchestrator.db.connect import connect
from orchestrator.intake import outcome, queue_intake
from orchestrator.paths import ROOT
from orchestrator.studio_home import migrate, stamp
from ui.mission_page import page, snapshot, turn_page

MAX_BODY = 500_000


class MissionHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    @contextmanager
    def _conn(self):
        conn = connect(self.server.db)
        try:
            yield conn
        finally:
            conn.close()

    def _local(self) -> bool:
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("origin")
        if self.headers.get("host") not in hosts or (origin and origin not in {f"http://{host}" for host in hosts}):
            self._json(403, {"error": "Mission Control answers this computer only"})
            return False
        return True

    def do_GET(self) -> None:
        if not self._local():
            return
        path = urlparse(self.path).path
        with self._conn() as conn:
            if path == "/health":
                self._json(200, {"ok": True, "service": "mission-control", "paused": mission_io.is_paused(conn)})
            elif path == "/":
                self._html(page(snapshot(conn), ROOT, stamp()))
            elif path == "/api/state":
                self._json(200, snapshot(conn))
            elif path.startswith("/turn/"):
                turn_id = path.removeprefix("/turn/")
                self._html(turn_page(turn_id, mission_io.turn_stages(conn, turn_id)))
            elif path.startswith("/api/turn/"):
                self._json(200, mission_io.turn_stages(conn, path.removeprefix("/api/turn/")))
            elif path.startswith("/api/event/"):
                try:
                    self._json(200, outcome(conn, path.removeprefix("/api/event/")))
                except LookupError:
                    self._json(404, {"error": "no such event"})
            else:
                self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if not self._local():
            return
        path = urlparse(self.path).path
        length = int(self.headers.get("content-length") or 0)
        if length > MAX_BODY:
            self._json(413, {"error": "request too large"})
            return
        raw = self.rfile.read(length).decode(errors="replace")
        form = (self.headers.get("content-type") or "").startswith("application/x-www-form-urlencoded")
        try:
            body = {key: values[0] for key, values in parse_qs(raw).items()} if form else json.loads(raw or "{}")
            if not isinstance(body, dict):
                raise ValueError("the body is not an object")
            with self._conn() as conn:
                if path == "/ask":
                    result = {"event": queue_intake(conn, str(body.get("bot") or ""), str(body.get("text") or ""))}
                elif path == "/pause":
                    paused = str(body.get("paused")).lower() in ("1", "true")
                    mission_io.set_paused(conn, paused)
                    result = {"paused": paused}
                else:
                    self._json(404, {"error": "not found"})
                    return
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
            return
        if form:
            self.send_response(303)
            self.send_header("location", "/")
            self.send_header("content-length", "0")
            self.end_headers()
            return
        self._json(200, result)

    def _send(self, status: int, kind: str, raw: bytes) -> None:
        self.send_response(status)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(raw)))
        self.send_header("x-content-type-options", "nosniff")
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, status: int, payload) -> None:
        self._send(status, "application/json", json.dumps(payload).encode())

    def _html(self, text: str) -> None:
        self._send(200, "text/html; charset=utf-8", text.encode())


def make_server(db: Path, port: int = 8811, run_migrations: bool = True) -> ThreadingHTTPServer:
    if run_migrations:
        migrate(db)
    server = ThreadingHTTPServer(("127.0.0.1", port), MissionHandler)
    server.daemon_threads = True
    server.db = db
    return server
