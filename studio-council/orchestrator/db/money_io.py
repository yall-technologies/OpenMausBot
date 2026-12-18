"""One job: log a money decision."""


def log_decision(conn, decision_id: str, amount: int, decided_by: str, logged_at: str) -> None:
    conn.execute(
        "INSERT INTO money_decisions (id, amount, decided_by, logged_at) VALUES (?, ?, ?, ?)",
        (decision_id, amount, decided_by, logged_at),
    )


def latest(conn):
    return conn.execute(
        "SELECT decided_by, amount FROM money_decisions ORDER BY logged_at DESC LIMIT 1"
    ).fetchone()
