"""One job: the loopback HTTP API for root-cause classification and replays."""

import json
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from orchestrator.db.connect import enable_foreign_keys
from orchestrator.db import root_cause_io as io
from orchestrator.replay import ReplayQueued, ReplayRefused, run as replay_run
from orchestrator.root_cause import classify

_REF = re.compile(r"[a-z0-9]{3,40}")
_MAX_BODY = 1_000_000


def open_tracker(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    enable_foreign_keys(conn)
    return conn


class TrainingHandler(BaseHTTPRequestHandler):
    server: "TrainingServer"

    def log_message(self, fmt: str, *args) -> None:
        print(f"training {self.address_string()} {fmt % args}", flush=True)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            host, port = self.server.server_address[:2]
            self._send(200, {"ok": True, "bind": host, "port": port})
            return
        match = re.fullmatch(r"/v1/root-causes/([a-z0-9]{3,40})", path)
        if match:
            self._cause(match.group(1))
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        match = re.fullmatch(r"/v1/failures/([a-z0-9]{3,40})/classify", path)
        if match:
            self._classify(match.group(1))
            return
        if path == "/v1/replays":
            self._replay()
            return
        from orchestrator import fix_http
        if fix_http.try_post(self, path):
            return
        self._send(404, {"error": "not found"})

    def _classify(self, failure_ref: str) -> None:
        if not _REF.fullmatch(failure_ref):
            self._send(400, {"error": "bad failure ref"})
            return
        body = self._body()
        if body is None:
            return
        conn = open_tracker(self.server.db_path)
        try:
            result = classify(
                conn, failure_ref,
                night=bool(body.get("night")),
                local_audit=bool(body.get("local_audit")),
                now=str(body.get("now") or ""),
            )
        except KeyError:
            self._send(404, {"error": "unknown failure"})
            return
        except (ReplayRefused, sqlite3.IntegrityError) as error:
            self._send(409, {"error": str(error)})
            return
        finally:
            conn.close()
        status = 202 if result.get("queued") else 200
        self._send(status, result)

    def _cause(self, failure_ref: str) -> None:
        conn = open_tracker(self.server.db_path)
        try:
            row = io.cause_row(conn, failure_ref)
        finally:
            conn.close()
        if row is None:
            self._send(404, {"error": "unknown cause"})
            return
        payload = dict(row)
        payload["evidence"] = json.loads(payload.pop("evidence_json"))
        self._send(200, payload)

    def _replay(self) -> None:
        body = self._body()
        if body is None:
            return
        failure_ref = str(body.get("failure_ref") or "")
        change = body.get("change")
        if not _REF.fullmatch(failure_ref) or not isinstance(change, dict):
            self._send(400, {"error": "failure_ref and change are required"})
            return
        conn = open_tracker(self.server.db_path)
        try:
            worktree = io.failure_worktree(conn, failure_ref)
            if worktree is None:
                self._send(404, {"error": "unknown failure"})
                return
            result = replay_run(
                conn, failure_ref, Path(worktree), change,
                night=bool(body.get("night")),
                local_audit=bool(body.get("local_audit")),
                now=str(body.get("now") or ""),
            )
            conn.commit()
        except ReplayQueued as queued:
            conn.commit()
            self._send(202, {"queued": queued.replay_id})
            return
        except (ReplayRefused, sqlite3.IntegrityError) as error:
            conn.rollback()
            self._send(409, {"error": str(error)})
            return
        finally:
            conn.close()
        self._send(200, result)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > _MAX_BODY:
            self._send(400, {"error": "body is empty or too large"})
            return None
        raw = self.rfile.read(length) if length else b"{}"
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            self._send(400, {"error": "body is not json"})
            return None
        if not isinstance(parsed, dict):
            self._send(400, {"error": "body must be an object"})
            return None
        return parsed

    def _send(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class TrainingServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], db_path: Path):
        self.db_path = Path(db_path)
        self.studio_root = Path(__file__).resolve().parents[1]
        super().__init__(address, TrainingHandler)


def serve(db_path: Path, host: str = "127.0.0.1", port: int = 0) -> TrainingServer:
    if host != "127.0.0.1":
        raise ValueError("training API binds to loopback only")
    return TrainingServer((host, port), db_path)
