"""Four preview faults. A failure is recorded with the release and becomes a task."""

from orchestrator.db.ids import new_id
from orchestrator.db.mission_store import chaos_for, record_chaos

FAULTS = ("database", "third_party", "slow", "session")


def run_fault(name: str, broken: bool) -> dict:
    if name not in FAULTS:
        raise ValueError(f"unknown fault {name}")
    if not broken:
        return {"ok": True, "message": f"{name} recovered"}
    messages = {
        "database": "the database is unreachable",
        "third_party": "the outside call failed",
        "slow": "the network did not answer in time",
        "session": "the session is not valid",
    }
    return {"ok": False, "message": messages[name]}


def record(studio, release_id: str, name: str, broken: bool, at: str) -> dict:
    result = run_fault(name, broken)
    with studio.unit.transaction():
        record_chaos(studio.unit.conn, release_id, name, int(result["ok"]), result["message"])
        item = None
        if not result["ok"]:
            item = new_id()
            studio.inbox.file_item(item, "bug", result["message"], None, [f"chaos:{name}"])
    return {"result": result, "item": item, "rows": chaos_for(studio.unit.conn, release_id)}
