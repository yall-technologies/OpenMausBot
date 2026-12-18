"""One job: store sign-in failures, abuse reports, and alerts."""


def add_failure(conn, row_id: str, account: str, at: str) -> None:
    conn.execute(
        "INSERT INTO signin_failures (id, account, at) VALUES (?, ?, ?)",
        (row_id, account, at),
    )


def failure_count(conn, account: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM signin_failures WHERE account = ?", (account,)
    ).fetchone()[0]


def add_alert(conn, row_id: str, kind: str, body: str, at: str) -> None:
    conn.execute(
        "INSERT INTO alerts (id, kind, body, at) VALUES (?, ?, ?, ?)",
        (row_id, kind, body, at),
    )


def alerts_for(conn, kind: str) -> list:
    return conn.execute("SELECT body FROM alerts WHERE kind = ? ORDER BY at", (kind,)).fetchall()


def open_report(conn, row_id: str, target: str, body: str) -> None:
    conn.execute(
        "INSERT INTO abuse_reports (id, target, body, state) VALUES (?, ?, ?, 'acted')",
        (row_id, target, body),
    )


def report_state(conn, row_id: str):
    return conn.execute("SELECT target, state, appeal FROM abuse_reports WHERE id = ?", (row_id,)).fetchone()


def appeal(conn, row_id: str, text: str) -> None:
    conn.execute("UPDATE abuse_reports SET appeal = ? WHERE id = ?", (text, row_id))
