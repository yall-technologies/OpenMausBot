"""Park a turn and keep a receipt the daemon can collect by send id."""

import sqlite3

from orchestrator.db.cell import cell


def park(conn, turn_id: str, seat: str, minutes: int, told: str, parked_at: str) -> None:
    conn.execute(
        "INSERT INTO parked_turns (turn_id, seat, retry_minutes, told, parked_at) VALUES (?, ?, ?, ?, ?)",
        (turn_id, seat, minutes, told, parked_at),
    )


def parked(conn, turn_id: str) -> dict:
    row = conn.execute(
        "SELECT seat, retry_minutes, told FROM parked_turns WHERE turn_id = ?",
        (turn_id,),
    ).fetchone()
    if row is None:
        raise LookupError(turn_id)
    return {"seat": cell(row, "seat", 0), "retry_minutes": cell(row, "retry_minutes", 1), "told": cell(row, "told", 2)}


def save_receipt(conn, send_id: str, receipt: str, result: str | None) -> None:
    conn.execute(
        "INSERT INTO turn_receipts (send_id, receipt, result) VALUES (?, ?, ?)",
        (send_id, receipt, result),
    )


def collect_receipt(conn, send_id: str) -> str:
    row = conn.execute("SELECT result FROM turn_receipts WHERE send_id = ?", (send_id,)).fetchone()
    if row is None or cell(row, "result", 0) is None:
        raise LookupError(send_id)
    conn.execute("UPDATE turn_receipts SET collected = 1 WHERE send_id = ?", (send_id,))
    return cell(row, "result", 0)
