"""One trail line built from dispatch rows."""

from orchestrator.db.dispatch_io import bots_for, insert_dispatch
from orchestrator.db.tx import transaction


def record(conn, item_id: str, bots: list[str]) -> None:
    with transaction(conn):
        for seq, bot in enumerate(bots, start=1):
            insert_dispatch(conn, item_id, bot, seq)


def trail_line(conn, item_id: str) -> str:
    bots = bots_for(conn, item_id)
    return "Trail: " + ", ".join(bots) + f", item {item_id}"
