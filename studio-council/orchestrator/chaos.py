"""Preview faults against the live database, a local upstream, and the session table."""

import sqlite3
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.db.ids import new_id
from orchestrator.db.mission_store import chaos_for, record_chaos
from orchestrator.db.session_store import issue, status
from orchestrator.db.unit import open_db

FAULTS = ("database", "third_party", "slow", "session")


def _bind(studio, conn) -> None:
    studio.unit.conn = conn
    studio.inbox.conn = conn
    studio.control.conn = conn
    studio.loops.conn = conn


def probe_database(studio) -> dict:
    live = studio.unit.conn
    error_type = ""
    failed = False
    try:
        live.close()
        try:
            live.execute("PRAGMA user_version")
        except sqlite3.ProgrammingError as exc:
            failed = True
            error_type = type(exc).__name__
    finally:
        restored = open_db(studio.db_path)
        _bind(studio, restored)
    try:
        restored.execute("PRAGMA user_version").fetchone()
        recovered = True
    except sqlite3.Error:
        recovered = False
    if not failed:
        return {"ok": True, "message": "database answered", "recovered": recovered, "error_type": error_type}
    return {"ok": False, "message": "the database is unreachable", "recovered": recovered, "error_type": error_type}


def _serve(status_code: int, body: bytes, delay: float = 0) -> tuple[ThreadingHTTPServer, str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if delay:
                import time
                time.sleep(delay)
            raw = body
            self.send_response(status_code)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, fmt, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    import threading
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/"


def _get(url: str, timeout: float) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode(errors="replace")
    except (TimeoutError, urllib.error.URLError, OSError):
        return 0, ""


def probe_third_party() -> dict:
    bad, bad_url = _serve(502, b"bad gateway")
    try:
        status_code, _body = _get(bad_url, 2)
    finally:
        bad.shutdown()
    good, good_url = _serve(200, b"ok")
    try:
        recovered_status, recovered_body = _get(good_url, 2)
    finally:
        good.shutdown()
    failed = status_code == 502
    recovered = recovered_status == 200 and recovered_body == "ok"
    if not failed:
        return {"ok": True, "message": "the outside call answered", "recovered": recovered, "error_type": "HTTPError"}
    return {"ok": False, "message": "the outside call failed", "recovered": recovered, "error_type": "HTTPError"}


def probe_slow() -> dict:
    slow, slow_url = _serve(200, b"late", delay=2)
    try:
        status_code, _body = _get(slow_url, 0.2)
    finally:
        slow.shutdown()
    fast, fast_url = _serve(200, b"ok")
    try:
        recovered_status, recovered_body = _get(fast_url, 2)
    finally:
        fast.shutdown()
    failed = status_code == 0
    recovered = recovered_status == 200 and recovered_body == "ok"
    if not failed:
        return {"ok": True, "message": "the network answered in time", "recovered": recovered, "error_type": "TimeoutError"}
    return {"ok": False, "message": "the network did not answer in time", "recovered": recovered, "error_type": "TimeoutError"}


def probe_session(studio, base: str, now: str) -> dict:
    issue(studio.unit.conn, "expired-token", "2000-01-01T00:00:00")
    bad_status, bad_body = _post(base + "/api/session", {"token": "expired-token", "now": now})
    valid = new_id()
    issue(studio.unit.conn, valid, "2099-01-01T00:00:00")
    good_status, good_body = _post(base + "/api/session", {"token": valid, "now": now})
    leaked = "Traceback" in bad_body
    failed = bad_status == 401 and "the session is not valid" in bad_body and not leaked
    recovered = good_status == 200 and "ok" in good_body and "true" in good_body
    return {
        "ok": not failed,
        "message": "the session is not valid",
        "recovered": recovered,
        "error_type": "expired",
        "status": status(studio.unit.conn, "expired-token", now),
    }


def _post(url: str, payload: dict) -> tuple[int, str]:
    import json
    data = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode(errors="replace")


def probe(name: str, studio, base: str | None, now: str) -> dict:
    if name == "database":
        return probe_database(studio)
    if name == "third_party":
        return probe_third_party()
    if name == "slow":
        return probe_slow()
    if name == "session":
        return probe_session(studio, base or "", now)
    raise ValueError(f"unknown fault {name}")


def record(studio, release_id: str, name: str, at: str, base: str | None = None) -> dict:
    result = probe(name, studio, base, at)
    with studio.unit.transaction():
        record_chaos(studio.unit.conn, release_id, name, int(result["ok"]), result["message"])
        item = None
        if not result["ok"]:
            item = new_id()
            studio.inbox.file_item(item, "bug", result["message"], None, [f"chaos:{name}"])
    return {"result": result, "item": item, "rows": chaos_for(studio.unit.conn, release_id)}
