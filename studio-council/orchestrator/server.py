"""HTTP API and inbox page. Listens on 127.0.0.1 only."""

import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.phase7_routes import route_phase7
from orchestrator.wave6_routes import route_wave6
from orchestrator.wave7_routes import route_wave7
from orchestrator.wave8_routes import route_wave8
from orchestrator.wave9_routes import route_wave9
from orchestrator.wave10_routes import route_wave10
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from orchestrator.db.inbox_store import InboxError
from orchestrator.db.inbox_store import InboxStore
from orchestrator.db.control_store import ControlStore
from orchestrator.db.unit import Unit, open_readonly

UI = Path(__file__).resolve().parents[1] / "ui"


class StudioHandler(BaseHTTPRequestHandler):
    studio = None
    ui_dir = UI

    def log_message(self, fmt: str, *args) -> None:
        return

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        # A release probe calls this server back for /health. Holding the lock across that call deadlocks.
        reentrant = parsed.path in {"/health", "/api/session"} or (
            method == "POST" and parsed.path in {"/api/release", "/api/chaos"}
        )
        try:
            body = self._body()
            if reentrant:
                status, payload, content_type = route(self.studio, method, parsed.path, body, query, self.ui_dir)
            else:
                with self.studio.lock:
                    status, payload, content_type = route(self.studio, method, parsed.path, body, query, self.ui_dir)
        except InboxError as exc:
            status, payload, content_type = exc.status, {"error": str(exc)}, "application/json"
        except FileExistsError as exc:
            status, payload, content_type = 409, {"error": str(exc)}, "application/json"
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            status, payload, content_type = 400, {"error": str(exc)}, "application/json"
        except Exception as exc:
            status, payload, content_type = 500, {"error": str(exc)}, "application/json"
        if content_type == "application/json":
            raw = json.dumps(payload).encode()
        else:
            raw = payload if isinstance(payload, bytes) else payload.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        if length > 1_000_000:
            raise ValueError("body too large")
        return json.loads(self.rfile.read(length).decode())


def make_server(studio, host: str = "127.0.0.1", port: int = 8811, ui_dir: Path = UI) -> ThreadingHTTPServer:
    from orchestrator.release_gate import release_ui
    problems = release_ui(ui_dir)
    if problems:
        raise ValueError("release gate: " + "; ".join(problems))
    if host != "127.0.0.1":
        raise ValueError("the studio page listens on 127.0.0.1 only")
    StudioHandler.studio = studio
    StudioHandler.ui_dir = ui_dir
    return ThreadingHTTPServer((host, port), StudioHandler)


def route(studio, method: str, path: str, body: dict, query: dict, ui_dir: Path):
    if method == "GET" and path == "/health":
        return 200, {"ok": True, "paused": _paused(studio)}, "application/json"
    if method == "GET" and path == "/":
        return 200, _page(studio, ui_dir), "text/html; charset=utf-8"
    if method == "GET" and path in {"/inbox.css", "/inbox.js", "/tokens.css"}:
        return _static(ui_dir, path[1:])
    if method == "GET" and path == "/api/inbox":
        return 200, _read_items(studio), "application/json"
    if method == "GET" and path == "/api/status":
        return 200, _read_status(studio), "application/json"
    if method == "GET" and path == "/api/gate-runs":
        return 200, _read_gates(studio), "application/json"
    if method == "GET" and path == "/api/schedules":
        return 200, studio.schedules.all(), "application/json"
    if method == "GET" and path == "/api/loops":
        usage = query.get("usage", ["ok"])[0] == "short"
        from orchestrator.loop_runner import order_loops
        stage = int(studio.control.control("stage") or "1")
        rows = [row for row in studio.loop_rows if int(row["stage"]) <= stage]
        return 200, {"order": [row["id"] for row in order_loops(rows, usage)]}, "application/json"
    if method == "GET" and path == "/api/loop-runs":
        return 200, studio.loops.runs(), "application/json"
    if method == "GET" and path == "/api/loop-cost":
        return 200, studio.loop_cost(), "application/json"
    if method == "GET" and path == "/api/routines":
        return 200, studio.routine_list(), "application/json"
    if method == "GET" and path == "/api/incidents":
        return 200, studio.loops.incidents(), "application/json"
    if method == "GET" and path == "/api/loops/report":
        now = datetime.fromisoformat(query.get("now", [datetime.now().isoformat(timespec="seconds")])[0])
        return 200, {"line": studio.loop_report(now)}, "application/json"
    if method == "GET" and path == "/api/out":
        who = query.get("to", [None])[0]
        return 200, studio.inbox.outs(who), "application/json"
    if method == "GET" and path == "/api/receipts":
        return 200, studio.inbox.receipts(query["message_id"][0]), "application/json"
    if method == "GET" and path == "/api/context/brief":
        return 200, {"brief": studio.brief(query["user"][0], query["project"][0])}, "application/json"
    if method == "POST" and path == "/api/messages":
        return 200, studio.message(body, body.get("now"), int(body.get("timeout_seconds", 1800))), "application/json"
    if method == "POST" and path.startswith("/api/messages/") and path.endswith("/started"):
        message_id = path.split("/")[3]
        studio.inbox.mark_started(message_id, float(body["minutes"]))
        return 200, {"ok": True}, "application/json"
    if method == "POST" and path.startswith("/api/inbox/") and path.endswith("/done"):
        item_id = path.split("/")[3]
        studio.checkoff(item_id, body["proof_ref"], body["proof_by"], body["worker"])
        return 200, {"ok": True}, "application/json"
    if method == "POST" and path == "/api/workspaces":
        branch = studio.register_workspace(body["slug"], body["title"], body["summary"], body["now"], bool(body.get("with_worktree")))
        return 201, {"branch": branch}, "application/json"
    if method == "POST" and path == "/api/schedules":
        return 201, studio.add_schedule(body["what"], body.get("workspace"), body.get("who") or "andy", datetime.fromisoformat(body["now"])), "application/json"
    if method == "POST" and path == "/api/tick":
        return 200, studio.tick(datetime.fromisoformat(body["now"]), bool(body.get("usage_short"))), "application/json"
    if method == "POST" and path == "/api/idle":
        return 200, {"planned": studio.idle(body["now"])}, "application/json"
    if method == "POST" and path == "/api/events":
        return 201, {"id": studio.record_event(body["kind"], body["now"], body.get("workspace"))}, "application/json"
    if method == "POST" and path == "/api/gate-runs":
        return 201, {"id": studio.record_gate(body["workspace"], body["command"], int(body["exit_code"]), body["output_path"], body["now"])}, "application/json"
    if method == "POST" and path == "/api/pause":
        if not body.get("confirm"):
            return 409, {"error": "confirm pause"}, "application/json"
        studio.pause_all()
        return 200, {"paused": studio.control.control("paused")}, "application/json"
    if method == "POST" and path == "/api/loops/propose":
        return 200, {"result": studio.loop_proposal(body["loop_id"])}, "application/json"
    if method == "POST" and path == "/api/loops/hand":
        return 200, studio.hand_run(body["loop_id"], datetime.fromisoformat(body["now"])), "application/json"
    if method == "POST" and path == "/api/routines/weekly":
        return 200, studio.weekly_upkeep(body["now"]), "application/json"
    if method == "POST" and path == "/api/loops/watch":
        return 200, {"handled": studio.watch_items(body["loop_id"], body["items"], body["now"])}, "application/json"
    if method == "POST" and path.startswith("/api/incidents/") and path.endswith("/close"):
        incident_id = path.split("/")[3]
        studio.loops.close_incident(incident_id, body["closed_at"], body.get("root_cause_id"), body.get("new_check_id"), body.get("status_note") or "")
        return 200, {"ok": True}, "application/json"
    if method == "POST" and path == "/api/inbound":
        if "secret" in body or "token" in body:
            raise InboxError(400, "do not send a secret to the studio")
        studio.loops.add_inbound(body["id"], body["source"], body["kind"], body["received_at"], body["payload_path"], int(body["signature_ok"]))
        return 201, {"ok": True}, "application/json"
    if method == "POST" and path == "/api/keys":
        if any(name in body for name in ("secret", "token", "value", "password")):
            raise InboxError(400, "the key registry never stores the secret")
        studio.loops.add_key(
            body["id"], body["capability_id"], body["vendor"], body["scope"], body["access"],
            body["used_by"], body["stored_in"], body["revoke_steps"], body["last_review_at"],
            body.get("proves_as"), body.get("proved_at"), body.get("expires_at"),
        )
        return 201, studio.loops.keys()[-1], "application/json"
    if method == "POST" and path == "/api/context/decisions":
        return 201, {"path": studio.save_decision(body["user"], body["decision"])}, "application/json"
    if method == "POST" and path == "/api/readback":
        return 200, studio.read_back(body["idea"], body["journeys"]), "application/json"
    if method == "POST" and path == "/api/readback/reaction":
        return 200, {"test": studio.save_reaction(body["journey"], body["answer"])}, "application/json"
    if method == "POST" and path == "/api/guard":
        return 200, studio.run_guard(Path(body["projects"]), Path(body["known"]), body["now"]), "application/json"
    if method == "POST" and path == "/api/root-causes":
        studio.loops.add_root_cause(body["id"], body["failure_kind"], body["summary"])
        return 201, {"ok": True}, "application/json"
    if method == "GET" and path == "/api/ledger":
        return 200, studio.inbox.ledger(query["message_id"][0]), "application/json"
    if method == "GET" and path == "/api/grounding":
        return 200, studio.inbox.grounding(query["message_id"][0]), "application/json"
    if method == "POST" and path == "/api/work-orders":
        return 201, {"id": studio.save_work_order(body["order"], body["now"])}, "application/json"
    if method == "POST" and path == "/api/preview":
        return 201, studio.open_preview(body["journeys"], bool(body.get("mock_approved"))), "application/json"
    if method == "POST" and path == "/api/preview/react":
        return 200, studio.react_preview(body["id"], body["journey"], body["answer"], body.get("note")), "application/json"
    if method == "POST" and path == "/api/release":
        return 200, studio.release(body["commands"], body["health"], body["now"]), "application/json"
    if method == "POST" and path == "/api/inspect":
        return 200, studio.inspect_pack(body["pack"], body["signed_by"], body["now"]), "application/json"
    if method == "POST" and path == "/api/lanes/claim":
        try:
            return 200, studio.claim_lane(body["slug"], body["now"]), "application/json"
        except ValueError as exc:
            return 409, {"error": str(exc)}, "application/json"
    if method == "POST" and path == "/api/budget":
        studio.record_budget(body["codes"], body["now"])
        return 200, {"allowed": studio.merge_allowed(body["kind"], body.get("override"), body["now"])}, "application/json"
    if method == "POST" and path == "/api/readiness":
        return 200, {"failed": studio.readiness(Path(body["log"]), body["now"])}, "application/json"
    if method == "POST" and path == "/api/brief":
        return 200, studio.engineering(body["goal"], Path(body["root"]), body["now"]), "application/json"
    if method == "POST" and path == "/api/design":
        return 200, {"problems": studio.design(Path(body["root"]), body["now"])}, "application/json"
    handled = route_phase7(studio, method, path, body)
    if handled is not None:
        return handled
    handled = route_wave6(studio, method, path, body)
    if handled is not None:
        return handled
    handled = route_wave7(studio, method, path, body)
    if handled is not None:
        return handled
    handled = route_wave8(studio, method, path, body)
    if handled is not None:
        return handled
    handled = route_wave9(studio, method, path, body)
    if handled is not None:
        return handled
    handled = route_wave10(studio, method, path, body, query)
    if handled is not None:
        return handled
    if method == "GET" and path == "/mission":
        from orchestrator.mission_control import render
        return 200, render(studio, query.get("item", [None])[0]), "text/html; charset=utf-8"
    if method == "GET" and path == "/mission.js":
        return _static(ui_dir, "mission.js")
    return 404, {"error": "not found"}, "application/json"


def _paused(studio) -> str:
    conn = open_readonly(studio.db_path)
    try:
        value = ControlStore(Unit(conn)).control("paused")
    finally:
        conn.close()
    return value or "0"


def _read_items(studio) -> list:
    conn = open_readonly(studio.db_path)
    try:
        return InboxStore(Unit(conn)).items()
    finally:
        conn.close()


def _read_status(studio) -> list:
    conn = open_readonly(studio.db_path)
    try:
        return ControlStore(Unit(conn)).status()
    finally:
        conn.close()


def _read_gates(studio) -> list:
    conn = open_readonly(studio.db_path)
    try:
        return ControlStore(Unit(conn)).gate_runs()
    finally:
        conn.close()


def _page(studio, ui_dir: Path) -> bytes:
    html = (ui_dir / "inbox.html").read_text()
    items = "".join(f"<li>{row['command']}</li>" for row in studio.control.gate_runs())
    return html.replace("<!--GATES-->", items or "<li>No gate runs yet.</li>").encode()


def _static(ui_dir: Path, name: str):
    root = ui_dir.resolve()
    path = (root / name).resolve()
    if root not in path.parents and path != root:
        return 404, {"error": "not found"}, "application/json"
    if not path.is_file():
        return 404, {"error": "not found"}, "application/json"
    kind = "text/css; charset=utf-8" if path.suffix == ".css" else "text/javascript; charset=utf-8"
    return 200, path.read_bytes(), kind
