"""One job: store inbound events and the items the collector pulls."""


def store(conn, row: dict) -> None:
    conn.execute("INSERT OR IGNORE INTO inbound_events (id) VALUES (?)", (row["id"],))
    conn.execute(
        "INSERT OR IGNORE INTO inbound_bodies (id, source, kind, received_at, payload)"
        " VALUES (?, ?, ?, ?, ?)",
        (row["id"], row["source"], row["kind"], row["received_at"], row["payload"]),
    )


def stored(conn, event_id: str):
    return conn.execute("SELECT id FROM inbound_bodies WHERE id = ?", (event_id,)).fetchone()


def bump_refused(conn) -> None:
    conn.execute(
        "INSERT INTO system_controls (key, value) VALUES ('refused_signatures', '1')"
        " ON CONFLICT(key) DO UPDATE SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT)"
    )


def refused(conn) -> int:
    row = conn.execute("SELECT value FROM system_controls WHERE key = 'refused_signatures'").fetchone()
    return int(row[0]) if row else 0


def waiting(conn) -> list:
    return conn.execute(
        "SELECT id, source, kind, received_at, payload FROM inbound_bodies"
        " WHERE pulled_at IS NULL OR pulled_at = '' ORDER BY received_at, id"
    ).fetchall()


def mark_pulled(conn, event_id: str, pulled_at: str) -> None:
    conn.execute("UPDATE inbound_bodies SET pulled_at = ? WHERE id = ?", (pulled_at, event_id))


def item_exists(conn, event_id: str) -> bool:
    return conn.execute("SELECT 1 FROM inbox_items WHERE id = ?", (event_id,)).fetchone() is not None


def insert_item(conn, event_id: str, kind: str, text: str, source: str) -> None:
    conn.execute(
        "INSERT INTO inbox_items (id, kind, text, source_message_ids) VALUES (?, ?, ?, ?)",
        (event_id, kind, source + "\n" + text, event_id),
    )


def item_count(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM inbox_items").fetchone()[0]
