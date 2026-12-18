"""One job: show the customer and money rows. A write raises."""

from orchestrator.db import panel_io


def show(conn) -> dict:
    return {"customers": panel_io.customers(conn), "money": panel_io.money(conn)}


def write(conn, table: str, row: dict) -> None:
    raise RuntimeError("the customers and money panels do not write")
