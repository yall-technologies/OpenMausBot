"""HTTP for Mission Control facts, owner notes, and the page watch."""

from orchestrator.db.ids import new_id
from orchestrator.db.mission_store import (
    add_audit, add_catalog, add_position, add_route, add_shot, add_trial, allow_push,
    ask_status, catalog_rows, owner_note, set_brakes, set_machine, set_report,
    set_step, stale_catalog, turn_off_harness, turn_on_harness,
)
from orchestrator.mission_board import board


def route_wave9(studio, method: str, path: str, body: dict):
    conn = studio.unit.conn
    if method == "GET" and path == "/api/mission":
        return 200, board(studio, body.get("item") if isinstance(body, dict) else None), "application/json"
    if method != "POST":
        return None
    if path == "/api/owner-notes":
        try:
            with studio.unit.transaction():
                row_id = owner_note(conn, body["kind"], body["body"], body["now"])
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 201, {"id": row_id}, "application/json"
    if path == "/api/audits":
        with studio.unit.transaction():
            return 201, {"id": add_audit(conn, body["scope"], body["now"])}, "application/json"
    if path == "/api/mission/push":
        with studio.unit.transaction():
            return 200, {"sent": allow_push(conn, body["item"], body["now"])}, "application/json"
    if path == "/api/status-asks":
        with studio.unit.transaction():
            count = ask_status(conn, body["panel"], body["now"])
            item = None
            if count >= 5:
                item = new_id()
                studio.inbox.file_item(item, "plan", f"design {body['panel']}", None, [f"asks:{body['panel']}"])
        return 200, {"count": count, "item": item}, "application/json"
    if path == "/api/catalog-rows":
        with studio.unit.transaction():
            add_catalog(conn, body["name"], body["owner"], body["test"], body.get("verified"), body["undo"])
        return 201, {"rows": catalog_rows(conn), "stale": stale_catalog(conn, body["now"])}, "application/json"
    if path == "/api/page-watch":
        if body.get("up"):
            return 200, {"item": None}, "application/json"
        with studio.unit.transaction():
            item = new_id()
            studio.inbox.file_item(item, "bug", "Mission Control is down", None, ["watch:mission"])
        return 200, {"item": item}, "application/json"
    if path == "/api/harness":
        with studio.unit.transaction():
            if body.get("off"):
                return 200, turn_off_harness(conn, body["id"]), "application/json"
            return 201, turn_on_harness(conn, body["agent"], body["now"]), "application/json"
    if path == "/api/mission/facts":
        with studio.unit.transaction():
            _facts(conn, body)
        return 201, {"ok": True}, "application/json"
    return None


def _facts(conn, body: dict) -> None:
    if "brakes" in body:
        row = body["brakes"]
        set_brakes(conn, int(row["attempt"]), row["plan"], int(row["escalations"]), int(row["minutes_left"]))
    for row in body.get("positions") or []:
        add_position(conn, row["decision"], row["model"], row["position"], int(row["signed"]))
    for row in body.get("machine") or []:
        set_machine(conn, row["model"], int(row["up"]), int(row["memory_mb"]), int(row["queue"]))
    for row in body.get("routes") or []:
        add_route(conn, row["item"], row["pick"])
    for row in body.get("steps") or []:
        set_step(conn, row["item"], int(row["step"]), row["state"])
    for row in body.get("shots") or []:
        add_shot(conn, row["size"], row["finding"])
    if body.get("report"):
        set_report(conn, body["report"]["day"], body["report"]["lines"])
    for name in body.get("trials") or []:
        add_trial(conn, name, body["now"])
