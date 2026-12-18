"""Rows for blocks, cards, billing, files, jobs, and the live bus."""

import sqlite3

from orchestrator.db.ids import new_id
from orchestrator.db.unit import rows


def add_block(conn, name: str, state: str, pattern_path: str, proof_test: str, owner: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO blocks (id, name, state, pattern_path, proof_test, owner_council) VALUES (?, ?, ?, ?, ?, ?)",
        (row_id, name, state, pattern_path, proof_test, owner),
    )
    return row_id


def block(conn, name: str) -> dict | None:
    found = rows(conn, "SELECT * FROM blocks WHERE name = ?", (name,))
    return found[0] if found else None


def set_pattern_item(conn, name: str, item_id: str) -> None:
    conn.execute("UPDATE blocks SET pattern_item = ? WHERE name = ?", (item_id, name))


def set_ready(conn, name: str) -> None:
    conn.execute("UPDATE blocks SET state = 'ready' WHERE name = ?", (name,))


def ask_card(conn, name: str, steps: str, at: str) -> dict:
    found = rows(conn, "SELECT * FROM setup_cards WHERE name = ?", (name,))
    if found:
        return {"id": found[0]["id"], "asked": False, "steps": found[0]["steps"]}
    row_id = new_id()
    conn.execute(
        "INSERT INTO setup_cards (id, name, steps, asked_at) VALUES (?, ?, ?, ?)",
        (row_id, name, steps, at),
    )
    return {"id": row_id, "asked": True, "steps": steps}


def opted_out(conn, recipient: str) -> bool:
    return bool(rows(conn, "SELECT recipient FROM opt_outs WHERE recipient = ?", (recipient,)))


def opt_out(conn, recipient: str, at: str) -> None:
    conn.execute("INSERT INTO opt_outs (recipient, at) VALUES (?, ?)", (recipient, at))


def send_out(conn, recipient: str, body: str, at: str) -> bool:
    if opted_out(conn, recipient):
        return False
    try:
        conn.execute(
            "INSERT INTO outbox (id, recipient, body, sent_at) VALUES (?, ?, ?, ?)",
            (new_id(), recipient, body, at),
        )
    except sqlite3.IntegrityError:
        return False
    return True


def outbox_count(conn, recipient: str) -> int:
    found = rows(conn, "SELECT COUNT(*) AS n FROM outbox WHERE recipient = ?", (recipient,))
    return int(found[0]["n"])


def accept_event(conn, signature_ok: int, fingerprint: str) -> bool:
    if int(signature_ok) != 1:
        raise ValueError("forged event")
    try:
        conn.execute(
            "INSERT INTO service_events (id, signature_ok, fingerprint, applied) VALUES (?, 1, ?, 1)",
            (new_id(), fingerprint),
        )
    except sqlite3.IntegrityError:
        return False
    return True


def save_file(conn, owner: str, name: str, kind: str, size: int) -> str:
    if size > 1000 or kind not in {"png", "jpg", "txt"}:
        raise ValueError("size or type refused")
    row_id = new_id()
    conn.execute(
        "INSERT INTO stored_files (id, owner, name, kind, bytes) VALUES (?, ?, ?, ?, ?)",
        (row_id, owner, name, kind, size),
    )
    return row_id


def read_file(conn, actor: str, file_id: str) -> dict:
    found = rows(conn, "SELECT * FROM stored_files WHERE id = ?", (file_id,))
    if not actor:
        raise ValueError("anonymous refused")
    if not found or found[0]["owner"] != actor:
        raise ValueError("stranger refused")
    return found[0]


def charge(conn, account: str, state: str, via: str, at: str) -> None:
    if via != "existing":
        raise ValueError("charges go through existing billing")
    order = ("trial", "upgrade", "downgrade", "failed_payment", "cancel", "refund")
    have = [row["state"] for row in rows(conn, "SELECT state FROM billing_events WHERE account = ? ORDER BY rowid", (account,))]
    if len(have) >= len(order) or state != order[len(have)]:
        raise ValueError(f"next state is {order[min(len(have), len(order) - 1)]}")
    conn.execute(
        "INSERT INTO billing_events (id, account, state, via, at) VALUES (?, ?, ?, ?, ?)",
        (new_id(), account, state, via, at),
    )


def life(conn, account: str) -> list[str]:
    return [row["state"] for row in rows(conn, "SELECT state FROM billing_events WHERE account = ? ORDER BY rowid", (account,))]


def payout(conn, account: str, kind: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO payouts (id, account, kind, at) VALUES (?, ?, ?, ?)",
        (row_id, account, kind, at),
    )
    return row_id


def observe(conn, name: str, exit_code: int, at: str) -> dict:
    if exit_code == 0:
        return {"sent_back": True, "seen_red_at": None}
    conn.execute(
        "INSERT INTO named_test_runs (name, exit_code, seen_red_at) VALUES (?, ?, ?) ON CONFLICT(name) DO UPDATE SET exit_code = excluded.exit_code, seen_red_at = excluded.seen_red_at",
        (name, exit_code, at),
    )
    return {"sent_back": False, "seen_red_at": at}


def run_job(conn, job: str, key: str, actor: str, at: str) -> bool:
    if actor == "stranger":
        raise ValueError("a stranger cannot trigger the job")
    try:
        conn.execute(
            "INSERT INTO job_runs (id, job, idempotency_key, actor, at) VALUES (?, ?, ?, ?, ?)",
            (new_id(), job, key, actor, at),
        )
    except sqlite3.IntegrityError:
        return False
    return True


def publish(conn, room: str, body: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO live_messages (id, room, body, at) VALUES (?, ?, ?, ?)",
        (row_id, room, body, at),
    )
    return row_id


def promote(conn, slug: str, at: str) -> str:
    row_id = new_id()
    conn.execute(
        "INSERT INTO learned_promotions (id, slug, data_class, at) VALUES (?, ?, 'learned', ?)",
        (row_id, slug, at),
    )
    return row_id
