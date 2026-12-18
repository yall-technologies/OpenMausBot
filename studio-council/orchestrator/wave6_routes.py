"""HTTP for the mini-app shape gate, blocks, billing, and the catalog."""

import json
from pathlib import Path

from orchestrator.app_gate import locked_edit
from orchestrator.app_shape import shape
from orchestrator.blocks import (
    api_call, deliver, install_audit, preview_secret, prove_block, red_first, register_block, use_block,
)
from orchestrator.catalog import add_component, add_term, hits, missing_shelves, rebuild
from orchestrator.db.block_store import (
    accept_event, ask_card, charge, life, opt_out, payout, promote, read_file, run_job, save_file, send_out,
)


def route_wave6(studio, method: str, path: str, body: dict):
    if method != "POST":
        return None
    conn = studio.unit.conn
    if path == "/api/shape":
        registry = json.loads(Path(body["registry"]).read_text())
        problems = shape(Path(body["root"]), registry, body.get("plan"))
        if body.get("changed"):
            problems.extend(f"locked {name}" for name in locked_edit(body["changed"], body.get("locked") or []))
        return 200, {"problems": problems}, "application/json"
    if path == "/api/blocks":
        with studio.unit.transaction():
            register_block(conn, body["name"], body["state"], body.get("pattern") or "", body.get("proof") or "", body["owner"])
        return 201, {"ok": True}, "application/json"
    if path == "/api/blocks/use":
        try:
            return 200, use_block(studio, body["name"], body["now"]), "application/json"
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
    if path == "/api/blocks/prove":
        with studio.unit.transaction():
            return 200, prove_block(conn, body["name"]), "application/json"
    if path == "/api/api-call":
        return 200, {"status": api_call(body.get("actor") or "", body["owner"])}, "application/json"
    if path == "/api/jobs":
        try:
            with studio.unit.transaction():
                ran = run_job(conn, body["job"], body["key"], body["actor"], body["now"])
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 200, {"ran": ran}, "application/json"
    if path == "/api/outbox":
        with studio.unit.transaction():
            if body.get("opt_out"):
                opt_out(conn, body["recipient"], body["now"])
            sent = send_out(conn, body["recipient"], body["body"], body["now"])
        return 200, {"sent": sent}, "application/json"
    if path == "/api/service-events":
        try:
            with studio.unit.transaction():
                applied = accept_event(conn, int(body["signature_ok"]), body["fingerprint"])
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 200, {"applied": applied}, "application/json"
    if path == "/api/files":
        try:
            with studio.unit.transaction():
                if body.get("read"):
                    return 200, read_file(conn, body.get("actor") or "", body["id"]), "application/json"
                row_id = save_file(conn, body["owner"], body["name"], body["kind"], int(body["bytes"]))
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 201, {"id": row_id}, "application/json"
    if path == "/api/billing":
        try:
            with studio.unit.transaction():
                charge(conn, body["account"], body["state"], body["via"], body["now"])
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
        return 200, {"life": life(conn, body["account"])}, "application/json"
    if path == "/api/payouts":
        with studio.unit.transaction():
            row_id = payout(conn, body["account"], body["kind"], body["now"])
        return 201, {"id": row_id}, "application/json"
    if path == "/api/cards":
        with studio.unit.transaction():
            card = ask_card(conn, body["name"], body["steps"], body["now"])
            if card["asked"]:
                studio.inbox.post(card["id"], "owner", card["steps"], "card", body["now"], None)
        return 200, card, "application/json"
    if path == "/api/secrets":
        try:
            return 200, {"state": preview_secret(body["entry"], body.get("env") or {}, body.get("code") or "")}, "application/json"
        except ValueError as exc:
            return 400, {"error": str(exc)}, "application/json"
    if path == "/api/install":
        return 200, {"problems": install_audit(Path(body["root"]))}, "application/json"
    if path == "/api/live":
        listeners = [[], []]
        with studio.unit.transaction():
            deliver(conn, body["room"], body["body"], body["now"], listeners)
        return 200, {"listeners": listeners}, "application/json"
    if path == "/api/promote":
        with studio.unit.transaction():
            row_id = promote(conn, body["slug"], body["now"])
        return 201, {"id": row_id}, "application/json"
    if path == "/api/red-first":
        with studio.unit.transaction():
            return 200, red_first(conn, body["name"], body["argv"], body["now"]), "application/json"
    if path == "/api/catalog":
        catalog = rebuild(Path(body["path"]))
        try:
            if body.get("term"):
                add_term(catalog, body["term"], body["meaning"])
            if body.get("job"):
                add_component(catalog, body["job"], body["component"])
        except ValueError as exc:
            return 409, {"error": str(exc)}, "application/json"
        found = hits(catalog, body.get("goal") or "")
        return 200, {"shelves": catalog["shelves"], "hits": found, "missing": missing_shelves(catalog, body.get("goal") or "", body.get("recorded") or [])}, "application/json"
    return None
