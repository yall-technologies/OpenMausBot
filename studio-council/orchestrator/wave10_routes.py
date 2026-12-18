"""HTTP for harness speech, chaos faults, and studio widgets."""

import re

from orchestrator.chaos import record
from orchestrator.db.ids import new_id
from orchestrator.db.mission_store import set_fit, turn_off_harness, turn_on_harness
from orchestrator.db.write_owner_ledger import write_owner_ledger
from orchestrator.widgets import answer, show


def route_wave10(studio, method: str, path: str, body: dict):
    if method != "POST":
        return None
    conn = studio.unit.conn
    if path == "/api/ideas/fit":
        with studio.unit.transaction():
            set_fit(conn, body["slug"], body["mission_fit"])
        return 200, {"ok": True}, "application/json"
    if path == "/api/harness/speak":
        match = re.match(r"Andy, turn on a harness for ([A-Za-z0-9-]+)", body["sentence"])
        if not match:
            return 400, {"error": "say Andy, turn on a harness for the agent"}, "application/json"
        agent = match.group(1)
        with studio.unit.transaction():
            write_owner_ledger(conn, "harness", f"turn on {agent}", "turn on", body["sentence"], "ask", body["now"])
            studio.inbox.post(new_id(), "andy", f"Read back: harness for {agent}", "readback", body["now"], None)
            turned = turn_on_harness(conn, agent, body["now"])
        return 201, {"agent": agent, "piece": "check", **turned}, "application/json"
    if path == "/api/harness/worse":
        with studio.unit.transaction():
            row = turn_off_harness(conn, body["id"])
        return 200, {"row": row, "line": "Harness off. The counted result got worse."}, "application/json"
    if path == "/api/chaos":
        return 200, record(studio, body["release"], body["fault"], bool(body.get("broken")), body["now"]), "application/json"
    if path == "/api/widgets":
        if body.get("answer"):
            with studio.unit.transaction():
                choice = answer(conn, body["item"], body["answer"])
            return 200, {"answer": choice, "widgets": show({"id": body["item"]}, body.get("switch", "0"))}, "application/json"
        return 200, {"widgets": show(body.get("item_row") or {"id": body["item"]}, body.get("switch", "0"))}, "application/json"
    return None
