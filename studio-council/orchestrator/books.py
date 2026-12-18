"""One job: show cash received apart from promised revenue."""

from orchestrator.db import books_io


def scoreboard(conn) -> dict:
    cash = []
    promised = []
    for txn_id, kind, amount in books_io.transactions(conn):
        (cash if kind == "cash" else promised).append((txn_id, amount))
    return {
        "cash_received": sum(amount for _txn, amount in cash),
        "cash_transactions": [txn for txn, _amount in cash],
        "promised_revenue": sum(amount for _txn, amount in promised),
        "promised_transactions": [txn for txn, _amount in promised],
    }


def guarantee_ok(conn, node_id: str) -> bool:
    return node_id in books_io.node_ids(conn)
