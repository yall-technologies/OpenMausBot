"""One job: store the one intake message, a late answer, and an Owner example."""


def message_count(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM intake_messages").fetchone()[0]


def send_message(conn, message_id: str, body: str, sent_at: str) -> None:
    conn.execute(
        "INSERT INTO intake_messages (id, body, sent_at) VALUES (?, ?, ?)",
        (message_id, body, sent_at),
    )


def insert_inbox(conn, item_id: str, text: str) -> None:
    conn.execute(
        "INSERT INTO inbox_items (id, kind, text, source_message_ids) VALUES (?, 'note', ?, ?)",
        (item_id, text, item_id),
    )


def insert_plan(conn, event_id: str, created_at: str) -> None:
    conn.execute(
        "INSERT INTO events (id, kind, state, created_at) VALUES (?, 'plan', 'queued', ?)",
        (event_id, created_at),
    )


def save_example(conn, example_id: str, name: str, example: str) -> None:
    conn.execute(
        "INSERT INTO owner_examples (id, name, example) VALUES (?, ?, ?)",
        (example_id, name, example),
    )
