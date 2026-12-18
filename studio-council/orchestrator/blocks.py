"""Building blocks, setup cards, and the checks those blocks have to pass."""

import shlex
import subprocess

from orchestrator.db.block_store import add_block, block, observe, publish, set_pattern_item, set_ready
from orchestrator.db.ids import new_id


def register_block(conn, name: str, state: str, pattern_path: str, proof_test: str, owner: str) -> str:
    return add_block(conn, name, state, pattern_path, proof_test, owner)


def use_block(studio, name: str, at: str) -> dict:
    row = block(studio.unit.conn, name)
    if row is None:
        raise ValueError(f"unregistered block {name}")
    if row["state"] == "ready":
        return {"state": "ready", "item": None}
    if row["pattern_item"]:
        return {"state": "not_yet", "item": row["pattern_item"]}
    item_id = new_id()
    with studio.unit.transaction():
        studio.inbox.file_item(item_id, "plan", f"pattern for {name} before first use", None, [f"block:{name}"])
        set_pattern_item(studio.unit.conn, name, item_id)
    return {"state": "not_yet", "item": item_id}


def prove_block(conn, name: str) -> dict:
    row = block(conn, name)
    if row is None:
        raise ValueError(f"unregistered block {name}")
    proc = subprocess.run(shlex.split(row["proof_test"]), capture_output=True)
    if proc.returncode != 0:
        return {"state": row["state"], "passed": False}
    set_ready(conn, name)
    return {"state": "ready", "passed": True}


def api_call(actor: str, owner: str) -> int:
    if not actor:
        return 401
    if actor != owner:
        return 403
    return 200


def red_first(conn, name: str, argv: list[str], at: str) -> dict:
    proc = subprocess.run(argv, capture_output=True)
    return observe(conn, name, proc.returncode, at)


def preview_secret(row: dict, env: dict, code: str) -> str:
    for key in row.get("secrets") or []:
        if key in code:
            raise ValueError(f"{key} is in code")
        if key not in env:
            raise ValueError(f"missing key {key}")
    return "open"


def install_audit(root) -> list[str]:
    import json
    problems = []
    manifest = root / "manifest.webmanifest"
    if not manifest.is_file():
        problems.append("manifest")
    else:
        data = json.loads(manifest.read_text())
        if not data.get("icons"):
            problems.append("manifest icons")
    if not (root / "offline.html").is_file():
        problems.append("offline")
    icon = root / "icons" / "icon-192.png"
    if not icon.is_file() or icon.stat().st_size == 0:
        problems.append("icon")
    return problems


def deliver(conn, room: str, body: str, at: str, listeners: list[list]) -> str:
    row_id = publish(conn, room, body, at)
    for inbox in listeners:
        inbox.append({"id": row_id, "body": body})
    return row_id
