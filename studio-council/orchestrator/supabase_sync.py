"""Read up to 500 outbox rows and mark them sent only after the transport returns."""

from orchestrator.db.sync_store import apply_batch, mark_sent, pending

LIMIT = 500


def sync_once(conn, transport=None) -> dict:
    batch = pending(conn)[:LIMIT]
    if not batch:
        return {"applied": 0, "order": [], "waiting": []}

    def local_apply(rows):
        return apply_batch(conn, rows)

    send = transport or local_apply
    try:
        changed = send(batch)
    except Exception as exc:
        return {"applied": 0, "order": [], "waiting": [row["seq"] for row in batch], "error": type(exc).__name__}
    for row in batch:
        mark_sent(conn, row["seq"])
    return {"applied": changed, "order": [row["seq"] for row in batch], "waiting": []}
