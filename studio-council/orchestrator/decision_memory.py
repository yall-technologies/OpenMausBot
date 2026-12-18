"""Write an owner_decision memory row from a ledger decision, carrying its id."""

from orchestrator.db.ids import new_id
from orchestrator.db.list_ledger import list_rows
from orchestrator.db.memory_io import insert_memory


def from_ledger(conn, ledger_id: str, now: str) -> str:
    row = next(item for item in list_rows(conn) if item["id"] == ledger_id)
    if row["kind"] != "decision":
        raise ValueError("owner_decision rows are written from ledger decisions")
    memory_id = new_id()
    insert_memory(conn, memory_id, "owner_decision", row["topic"], row["statement"], "owner", ledger_id, row["topic"], now, "proven")
    return memory_id
