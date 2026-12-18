"""An idea names the blocks it needs. A missing block fails. A not-yet block is planned first."""

from orchestrator.blocks import use_block
from orchestrator.db.block_store import block


def intend(studio, blocks: list[str], at: str) -> dict:
    planned = []
    for name in blocks:
        row = block(studio.unit.conn, name)
        if row is None:
            raise ValueError(f"unregistered block {name}")
        if row["state"] == "not_yet":
            planned.append(use_block(studio, name, at)["item"])
    return {"planned": planned}
