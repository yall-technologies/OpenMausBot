"""One job: journal offline writes and replay them once."""

import os

from orchestrator.db import journal_io


def record(conn, row: dict) -> None:
    if os.environ.get("STUDIO_OFFLINE") != "1":
        raise RuntimeError("online writes go through studio_api.append")
    journal_io.insert(conn, row)
    conn.commit()


def replay(conn, sent_at: str) -> list[str]:
    sent = []
    for row in journal_io.unsent(conn):
        journal_io.mark_sent(conn, row[0], sent_at)
        sent.append(row[0])
    return sent
