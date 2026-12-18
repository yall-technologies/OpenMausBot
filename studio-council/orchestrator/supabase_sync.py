"""Read up to 500 outbox rows and mark them sent only after apply returns."""

from orchestrator.db.sync_store import apply_batch, mark_sent, pending

LIMIT = 500


def sync_once(conn, network: bool = True) -> dict:
    batch = pending(conn)[:LIMIT]
    if not network:
        return {"applied": 0, "waiting": [row["seq"] for row in batch]}
    changed = apply_batch(conn, batch)
    for row in batch:
        mark_sent(conn, row["seq"])
    return {"applied": changed, "order": [row["seq"] for row in batch]}
