"""One job: read and write the offline journal."""


def insert(conn, row: dict) -> None:
    conn.execute(
        "INSERT INTO journal (id, stream, stream_seq, kind, payload, occurred_at, sent_at)"
        " VALUES (?, ?, ?, ?, ?, ?, NULL)",
        (row["id"], row["stream"], row["stream_seq"], row["kind"], row["payload"], row["occurred_at"]),
    )


def unsent(conn) -> list:
    return conn.execute(
        "SELECT id, stream, stream_seq, kind, payload, occurred_at FROM journal"
        " WHERE sent_at IS NULL ORDER BY occurred_at, stream_seq"
    ).fetchall()


def mark_sent(conn, row_id: str, sent_at: str) -> None:
    conn.execute("UPDATE journal SET sent_at = ? WHERE id = ? AND sent_at IS NULL", (sent_at, row_id))


def count_rows(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM journal").fetchone()[0]
