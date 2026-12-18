"""HTTP for screen signals, a planted drop, and a design trial."""

from orchestrator.preview_loop import answer_journey, close_note, open_preview, view
from orchestrator.screen_signals import (
    from_audit, from_journey, from_owner, from_posthog, hold_level, night_score,
    plan_signals, ship_trial,
)
from orchestrator.db.signal_store import recall_patterns, signal_columns


def route_wave11(studio, method: str, path: str, body: dict, query: dict):
    conn = studio.unit.conn
    if method == "GET" and path == "/api/signals/columns":
        return 200, {"columns": signal_columns(conn)}, "application/json"
    if method == "GET" and path == "/api/preview":
        return 200, view(studio, query.get("release", [""])[0], query.get("now", [""])[0]), "application/json"
    if method == "GET" and path == "/api/signals/recall":
        screen_type = query.get("screen_type", [""])[0]
        return 200, {"patterns": recall_patterns(conn, screen_type)}, "application/json"
    if method == "POST" and path.startswith("/api/preview/"):
        with studio.unit.transaction():
            if path == "/api/preview/open":
                return 200, open_preview(studio, body["release"], body["journeys"], body.get("verdict_at"), body["now"]), "application/json"
            if path == "/api/preview/answer":
                return 200, answer_journey(studio, body["release"], body["name"], body["kind"], body.get("note"), body["now"]), "application/json"
            if path == "/api/preview/close":
                return 200, close_note(
                    studio, body["release"], body["item"], body["proof_ref"], body["proof_by"], body["worker"], body["now"],
                ), "application/json"
        return None
    if method != "POST" or not path.startswith("/api/signals/"):
        return None
    app, screen, period = body["app"], body["screen"], body.get("period", "2026-12-18")
    with studio.unit.transaction():
        if path == "/api/signals/posthog":
            return 200, {"rows": from_posthog(conn, app, screen, period, body["numbers"])}, "application/json"
        if path == "/api/signals/audit":
            return 200, {"rows": from_audit(conn, app, screen, period, body["violations"], body["lighthouse"])}, "application/json"
        if path == "/api/signals/journey":
            return 200, {"rows": from_journey(conn, app, screen, period, body["numbers"])}, "application/json"
        if path == "/api/signals/owner":
            return 200, {"row": from_owner(conn, app, screen, period, body["message"])}, "application/json"
        if path == "/api/signals/night":
            return 200, {"rows": night_score(conn, app, screen, period, body["numbers"])}, "application/json"
        if path == "/api/signals/level":
            hold_level(conn, app, screen, body["level"])
            return 200, {"ok": True}, "application/json"
        if path == "/api/signals/drop":
            item = plan_signals(studio, app, screen, period, body["numbers"])
            return 200, {"item": item}, "application/json"
        if path == "/api/signals/trial":
            row = ship_trial(
                studio, app, screen, body["screen_type"], body["change"],
                body["before"], body["after"], body["shot"], body["now"],
            )
            return 200, {"trial": row}, "application/json"
    return None
