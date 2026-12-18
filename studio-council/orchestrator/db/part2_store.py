"""Release rows, asks, replies, and the report views."""

import sqlite3

from orchestrator.db.unit import rows


def save_measure(conn: sqlite3.Connection, name: str, inputs_hash: str, result: str) -> None:
    found = rows(conn, "SELECT result FROM measures WHERE name = ? AND inputs_hash = ?", (name, inputs_hash))
    if found and found[0]["result"] != result:
        raise ValueError("a re-run with unchanged inputs and a changed result is refused")
    if not found:
        conn.execute(
            "INSERT INTO measures (name, inputs_hash, result) VALUES (?, ?, ?)",
            (name, inputs_hash, result),
        )


def save_ship(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO ship_releases (id, pull_request, merge_commit, live_build, database_changes, backup, three_way, matched_at, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row["pull_request"], row["merge_commit"], row["live_build"], row["database_changes"],
            row["backup"], row["three_way"], row["matched_at"], row["status"],
        ),
    )


def ship(conn: sqlite3.Connection, row_id: str) -> dict:
    return rows(conn, "SELECT * FROM ship_releases WHERE id = ?", (row_id,))[0]


def save_time(conn: sqlite3.Connection, kind: str, seconds: float) -> None:
    conn.execute(
        "INSERT INTO rehearsal_times (kind, seconds) VALUES (?, ?) ON CONFLICT(kind) DO UPDATE SET seconds = excluded.seconds",
        (kind, seconds),
    )


def times(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT kind, seconds FROM rehearsal_times ORDER BY kind")


def save_invite(conn: sqlite3.Connection, row_id: str, app: str, account: str, family: int, seq: int) -> None:
    conn.execute(
        "INSERT INTO invites (id, app, account, family, seq) VALUES (?, ?, ?, ?, ?)",
        (row_id, app, account, family, seq),
    )


def invites(conn: sqlite3.Connection, app: str) -> list[dict]:
    return rows(conn, "SELECT * FROM invites WHERE app = ? ORDER BY seq", (app,))


def save_session(conn: sqlite3.Connection, row_id: str, app: str, journeys: str, stuck: str | None, words: str) -> None:
    conn.execute(
        "INSERT INTO week_sessions (id, app, journeys, stuck, words) VALUES (?, ?, ?, ?, ?)",
        (row_id, app, journeys, stuck, words),
    )


def save_request(conn: sqlite3.Connection, row_id: str, session_id: str, journey: str, text: str) -> None:
    conn.execute(
        "INSERT INTO request_lines (id, session_id, journey, text) VALUES (?, ?, ?, ?)",
        (row_id, session_id, journey, text),
    )


def requests_for(conn: sqlite3.Connection, session_id: str) -> list[dict]:
    return rows(conn, "SELECT * FROM request_lines WHERE session_id = ?", (session_id,))


def save_reply(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO customer_replies (id, question, source_row, reply, model, graded_by, wrong) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (row["id"], row["question"], row["source_row"], row["reply"], row["model"], row["graded_by"], row["wrong"]),
    )


def replies(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM customer_replies ORDER BY id")


def update_reply_grade(conn: sqlite3.Connection, row_id: str, grader: str, wrong: int) -> None:
    updated = conn.execute(
        "UPDATE customer_replies SET graded_by = ?, wrong = ? WHERE id = ?",
        (grader, wrong, row_id),
    )
    if updated.rowcount != 1:
        raise ValueError("no reply to grade")


def charge_payment(conn: sqlite3.Connection, row_id: str, account: str, key: str, amount: int, state: str) -> dict:
    if amount <= 0:
        raise ValueError("a charge must be a positive amount")
    if state not in {"failed", "recovered"}:
        raise ValueError("unknown payment state")
    found = rows(conn, "SELECT * FROM payment_ledger WHERE idempotency_key = ?", (key,))
    if found:
        return found[0]
    conn.execute(
        "INSERT INTO payment_ledger (id, account, idempotency_key, state, amount) VALUES (?, ?, ?, ?, ?)",
        (row_id, account, key, state, amount),
    )
    return rows(conn, "SELECT * FROM payment_ledger WHERE idempotency_key = ?", (key,))[0]


def mark_payment_recovered(conn: sqlite3.Connection, key: str) -> dict:
    conn.execute(
        "UPDATE payment_ledger SET state = 'recovered' WHERE idempotency_key = ? AND state = 'failed'",
        (key,),
    )
    found = rows(conn, "SELECT * FROM payment_ledger WHERE idempotency_key = ?", (key,))
    if not found or found[0]["state"] != "recovered":
        raise ValueError("payment did not recover")
    return found[0]


def payment_total(conn: sqlite3.Connection, account: str | None = None) -> int:
    if account is None:
        found = rows(conn, "SELECT COALESCE(SUM(amount), 0) AS n FROM payment_ledger")
    else:
        found = rows(conn, "SELECT COALESCE(SUM(amount), 0) AS n FROM payment_ledger WHERE account = ?", (account,))
    return int(found[0]["n"])


def save_ask(conn: sqlite3.Connection, row: dict) -> None:
    conn.execute(
        "INSERT INTO owner_asks (id, n, kind, deadline, recommendation, asked_at, status, reason, owner_only, ask_count) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row["id"], row["n"], row["kind"], row.get("deadline"), row.get("recommendation"), row.get("asked_at"),
            row["status"], row.get("reason"), row.get("owner_only", 0), row.get("ask_count", 0),
        ),
    )


def asks(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT * FROM owner_asks ORDER BY n")


def mark_ask(conn: sqlite3.Connection, row_id: str, status: str, reason: str | None, asked_at: str | None, ask_count: int) -> None:
    conn.execute(
        "UPDATE owner_asks SET status = ?, reason = ?, asked_at = ?, ask_count = ? WHERE id = ?",
        (status, reason, asked_at, ask_count, row_id),
    )


def save_default(conn: sqlite3.Connection, choice: str, value: str) -> None:
    conn.execute(
        "INSERT INTO part2_defaults (choice, value) VALUES (?, ?) ON CONFLICT(choice) DO UPDATE SET value = excluded.value",
        (choice, value),
    )


def defaults(conn: sqlite3.Connection) -> list[dict]:
    return rows(conn, "SELECT choice, value FROM part2_defaults ORDER BY choice")
