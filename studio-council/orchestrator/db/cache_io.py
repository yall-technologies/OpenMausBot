"""One job: read and write the offline cache."""


def put(conn, key: str, body: str) -> None:
    conn.execute(
        "INSERT INTO read_cache (key, body) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET body = excluded.body",
        (key, body),
    )


def get(conn, key: str):
    return conn.execute("SELECT body FROM read_cache WHERE key = ?", (key,)).fetchone()
