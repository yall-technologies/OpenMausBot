"""HTTP for model-call limits, outside-user arming, and design checks."""

from datetime import datetime
from pathlib import Path

from orchestrator.arm import fail_check, heartbeat_alert, open_user, start_collector
from orchestrator.design_rules import record_screen
from orchestrator.intent import intend
from orchestrator.model_call import allow, guard, run_eval


def route_wave7(studio, method: str, path: str, body: dict):
    if method != "POST":
        return None
    conn = studio.unit.conn
    if path == "/api/model-call":
        guarded = guard(body["text"], body["action"])
        span = None
        if body.get("event_id"):
            span = {
                "event_id": body["event_id"], "workspace": body["workspace"],
                "milestone": body["milestone"], "model": body["model"],
            }
        try:
            with studio.unit.transaction():
                count = allow(conn, body["user"], int(body["limit"]), body["now"], span)
        except ValueError as exc:
            return 429, {"error": str(exc), "action": guarded["action"]}, "application/json"
        return 200, {"action": guarded["action"], "text": guarded["text"], "count": count, "span": span}, "application/json"
    if path == "/api/model-eval":
        with studio.unit.transaction():
            return 200, run_eval(conn, body["now"]), "application/json"
    if path == "/api/intent":
        try:
            return 200, intend(studio, body["blocks"], body["now"]), "application/json"
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
    if path == "/api/outside":
        with studio.unit.transaction():
            return 201, open_user(conn, body["kind"]), "application/json"
    if path == "/api/outside/start":
        return 200, start_collector(studio, body["account"], body["now"]), "application/json"
    if path == "/api/outside/fail":
        with studio.unit.transaction():
            return 200, fail_check(conn, body["account"], body["name"]), "application/json"
    if path == "/api/heartbeat-alert":
        with studio.unit.transaction():
            opened = heartbeat_alert(conn, Path(body["stamp"]) if body.get("stamp") else Path("/no/such"), datetime.fromisoformat(body["now"]))
        return 200, {"opened": opened}, "application/json"
    if path == "/api/screen-score":
        with studio.unit.transaction():
            ok = record_screen(conn, body["screen"], int(body["score"]), bool(body["new"]), body["now"])
        return 200, {"ok": ok}, "application/json"
    return None
