"""A turn past its caller's limit returns a receipt and finishes for the daemon to collect."""

from orchestrator.db.park_io import collect_receipt, save_receipt


def start(conn, send_id: str, limit: float, elapsed: float, finish) -> dict:
    if elapsed <= limit:
        return {"receipt": None, "result": finish()}
    receipt = f"receipt {send_id}"
    result = finish()
    save_receipt(conn, send_id, receipt, result)
    return {"receipt": receipt, "result": None}


def collect(conn, send_id: str) -> str:
    return collect_receipt(conn, send_id)
