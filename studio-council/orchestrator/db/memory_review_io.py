"""One job: find and stamp memory rows whose review date has passed."""


def due(conn, now: str) -> list:
    return conn.execute(
        "SELECT id FROM memory_reviews WHERE review_by < ? AND rechecked_at IS NULL ORDER BY id",
        (now,),
    ).fetchall()


def stamp(conn, row_id: str, now: str) -> None:
    conn.execute("UPDATE memory_reviews SET rechecked_at = ? WHERE id = ?", (now, row_id))
