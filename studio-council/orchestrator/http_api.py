"""Loopback HTTP API for briefs, brakes, and the planner."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from orchestrator.brief_check import BriefError
from orchestrator.db.apply_sql import apply_dir
from orchestrator.db.memory_io import ensure_archive
from orchestrator.db.scenario_io import ensure_plan_columns
from orchestrator.db.tx import open_db
from orchestrator.escalation import EscalationError
from orchestrator.paths import ROOT
from orchestrator.plan_b import PlanError
from orchestrator.db.demo_seed import seed_demo
from orchestrator.db.mission_io import snapshot as mission_snapshot
from orchestrator.model_probe import ProbeError, probe_models, write_notes
from orchestrator.research_run import run_research
from orchestrator.intent_check import validate_disagreement
from orchestrator.serve_andy import andy_packet, store_intent
from orchestrator.serve_brakes import apply_brake, apply_escalation, set_pause
from orchestrator.serve_briefs import compile_many, jail, jail_new
from orchestrator.memory_recall import recall
from orchestrator.memory_store import put as remember_row
from orchestrator.serve_plans import simulate
from orchestrator.serve_pushback import gate_locked, preference, record_objection, record_override, record_reply
from orchestrator.serve_wave5 import dispatch as wave5
from orchestrator.serve_wave6 import dispatch as wave6
from orchestrator.status import office_status
from orchestrator.team_file import load as load_team

UI = ROOT / "ui"
MIGRATIONS = (
    "0001_studio_core.sql",
    "0020_briefs.sql",
    "0021_brakes.sql",
    "0022_intent.sql",
    "0023_memory_guard.sql",
    "0024_planner.sql",
    "0025_pushback.sql",
    "0026_memory_fts.sql",
    "0027_memory_archive.sql",
    "0028_plan_graph.sql",
    "0029_status_view.sql",
    "0030_reuse.sql",
    "0031_statements.sql",
    "0032_dispatch.sql",
    "0033_capabilities.sql",
    "0034_plan_scenarios.sql",
    "0035_promises.sql",
    "0036_ripple_links.sql",
    "0037_handoffs.sql",
    "0038_principles.sql",
    "0039_replans.sql",
)
MAX_BODY = 1_000_000


def prepare(conn) -> None:
    apply_dir(conn, ROOT / "db" / "migrations", list(MIGRATIONS))
    ensure_archive(conn)
    ensure_plan_columns(conn)


def ensure_demo(work_root: Path) -> Path:
    demo = work_root / "demo"
    barn = demo / "web" / "app" / "(app)" / "barn"
    components = demo / "web" / "components" / "barn"
    barn.mkdir(parents=True, exist_ok=True)
    components.mkdir(parents=True, exist_ok=True)
    page = barn / "page.tsx"
    stock = components / "Stock.tsx"
    listing = components / "List.tsx"
    if not page.exists():
        page.write_text("export function BarnPage() { return null }\n")
    if not stock.exists():
        stock.write_text("export function Stock(level) { return level }\n")
    if not listing.exists():
        listing.write_text("export function List() { return null }\n")
    return demo


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "Studio/1"

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            self._send(200, {"ok": True})
            return
        if path == "/v1/mission":
            with self.server.app["lock"]:
                self._send(200, mission_snapshot(self.server.app["conn"]))
            return
        if path == "/v1/team":
            doc = load_team()
            bots = [{"name": bot["name"], "title": bot["title"], "model": bot["model"]} for bot in doc["bots"]]
            self._send(200, {"bots": bots})
            return
        if path.startswith("/v1/recall"):
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            question = (query.get("q") or [""])[0]
            workspace = (query.get("workspace") or [""])[0]
            with self.server.app["lock"]:
                rows = recall(self.server.app["conn"], question, workspace=workspace)
            self._send(200, {"results": rows})
            return
        if path == "/studio.js":
            self._bytes(200, (UI / "studio.js").read_bytes(), "text/javascript; charset=utf-8")
            return
        if path == "/studio.css":
            self._bytes(200, (UI / "studio.css").read_bytes(), "text/css; charset=utf-8")
            return
        if path in ("/", "/studio"):
            self._bytes(200, (UI / "studio.html").read_bytes(), "text/html; charset=utf-8")
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._send(413, {"error": "body too large"})
            return
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode())
        except json.JSONDecodeError:
            self._send(400, {"error": "body is not json"})
            return
        try:
            with self.server.app["lock"]:
                status, body = self._post(path, payload)
        except BriefError as exc:
            status, body = 422, {"error": str(exc)}
        except PlanError as exc:
            status, body = 422, {"error": str(exc)}
        except EscalationError as exc:
            status, body = 422, {"error": str(exc)}
        except PermissionError as exc:
            status, body = 403, {"error": str(exc)}
        except ValueError as exc:
            status, body = 422, {"error": str(exc)}
        except ProbeError as exc:
            status, body = 422, {"error": str(exc)}
        self._send(status, body)

    def _post(self, path: str, payload: dict) -> tuple[int, dict]:
        app = self.server.app
        routed = wave5(path, payload, app)
        if routed is not None:
            return routed
        routed = wave6(path, payload, app)
        if routed is not None:
            return routed
        if path == "/v1/briefs":
            return 200, {"briefs": compile_many(app["conn"], app["work_root"], payload)}
        if path == "/v1/brakes":
            return 200, apply_brake(app["conn"], payload)
        if path == "/v1/escalations":
            return 200, apply_escalation(app["conn"], payload, app["council"])
        if path == "/v1/plans/simulate":
            return 200, simulate(app["conn"], payload)
        if path == "/v1/pause":
            return 200, set_pause(app["conn"], True)
        if path == "/v1/resume":
            return 200, set_pause(app["conn"], False)
        if path == "/v1/andy/packet":
            return 200, andy_packet(app["conn"], str(payload.get("owner_text") or ""), str(payload.get("workspace") or ""))
        if path == "/v1/intent":
            return 200, store_intent(app["conn"], str(payload.get("text") or ""), str(payload.get("inbox_id") or ""))
        if path == "/v1/disagreement":
            validate_disagreement(payload)
            return 200, {"ok": True}
        if path == "/v1/models/probe":
            notes = probe_models(str(payload.get("base_url") or ""))
            target = jail_new(app["work_root"], str(payload.get("out") or "model_notes.json"))
            if target.is_dir():
                target = target / "model_notes.json"
            write_notes(target, notes)
            return 200, {"notes": notes, "path": str(target)}
        if path == "/v1/memory":
            row_id = remember_row(
                app["conn"],
                kind=str(payload.get("kind") or "lesson"),
                title=str(payload.get("title") or ""),
                body=str(payload.get("body") or ""),
                trust=str(payload.get("trust") or "unproven"),
                workspace=str(payload.get("workspace") or ""),
                role=str(payload.get("role") or ""),
                task_kind=str(payload.get("task_kind") or ""),
                embedding=payload.get("embedding"),
                embedding_model=str(payload.get("embedding_model") or ""),
            )
            return 200, {"id": row_id}
        if path == "/v1/recall":
            rows = recall(
                app["conn"],
                str(payload.get("question") or ""),
                workspace=str(payload.get("workspace") or ""),
                role=str(payload.get("role") or ""),
                task_kind=str(payload.get("task_kind") or ""),
                model=str(payload.get("model") or "nomic-embed-text"),
                query_embedding=payload.get("embedding"),
            )
            return 200, {"results": rows}
        if path == "/v1/replies":
            return 200, record_reply(app["conn"], str(payload.get("role") or ""), payload.get("reply") or {})
        if path == "/v1/objections":
            worktree = jail(app["work_root"], str(payload.get("worktree") or "demo"))
            return 200, record_objection(app["conn"], worktree, payload)
        if path == "/v1/gates/locked":
            worktree = jail(app["work_root"], str(payload.get("worktree") or "demo"))
            return 200, gate_locked(app["conn"], worktree, str(payload.get("milestone") or ""), str(payload.get("path") or ""))
        if path == "/v1/preference":
            return 200, preference(str(payload.get("owner_text") or ""), bool(payload.get("table_exists")))
        if path == "/v1/status":
            return 200, office_status(app["conn"], str(payload.get("role") or ""), str(payload.get("question") or ""), str(payload.get("workspace") or ""))
        if path == "/v1/overrides":
            return 200, record_override(app["conn"], str(payload.get("owner_words") or ""), str(payload.get("council_case") or ""))
        if path == "/v1/research":
            worktree = jail(app["work_root"], str(payload.get("worktree") or "demo"))
            return 200, run_research(
                app["conn"], worktree, str(payload.get("topic") or ""),
                list(payload.get("urls") or []), str(payload.get("question") or ""),
            )
        return 404, {"error": "not found"}

    def _send(self, status: int, body: dict) -> None:
        raw = json.dumps(body).encode()
        self._bytes(status, raw, "application/json; charset=utf-8")

    def _bytes(self, status: int, raw: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)


def serve(db_path: Path, work_root: Path, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    if host != "127.0.0.1":
        raise PermissionError("the studio API binds to loopback only")
    conn = open_db(db_path)
    prepare(conn)
    ensure_demo(work_root)
    seed_demo(conn, work_root.resolve())
    httpd = ThreadingHTTPServer((host, port), StudioHandler)
    httpd.app = {
        "conn": conn,
        "work_root": work_root.resolve(),
        "council": None,
        "db": Path(db_path),
        "lock": threading.Lock(),
    }
    return httpd
