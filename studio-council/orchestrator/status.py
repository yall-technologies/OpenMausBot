"""Office answers status? from the latest forecast and the last proof."""

from orchestrator.db.status_io import office_row


def office_status(conn, role: str, question: str, workspace: str) -> dict:
    if role != "office" or question.strip().lower() != "status?":
        raise ValueError("office answers status?")
    row = office_row(conn, workspace)
    if row is None or not row["last_proof"]:
        raise ValueError("no status for this workspace")
    return {"milestone": row["milestone"], "last_proof": row["last_proof"], "p80": row["p80_finish"]}
