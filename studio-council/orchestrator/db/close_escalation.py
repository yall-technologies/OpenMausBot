"""Close one escalation only when a playbook row exists. Does not alter escalations."""

import sqlite3


def close_escalation(conn: sqlite3.Connection, escalation_id: str, playbook_id: str, closed_at: str) -> None:
    if not playbook_id:
        raise ValueError("an escalation cannot close without a playbook")
    found = conn.execute("SELECT 1 FROM playbooks WHERE signature = ?", (playbook_id,)).fetchone()
    if found is None:
        raise ValueError("an escalation cannot close without a playbook")
    conn.execute(
        "INSERT INTO escalation_closes (escalation_id, playbook_id, closed_at) VALUES (?, ?, ?)",
        (escalation_id, playbook_id, closed_at),
    )
