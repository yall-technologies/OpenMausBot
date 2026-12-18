"""One job: serve the cached pack when the studio is offline."""

import os

from orchestrator.db import cache_io


def remember(conn, key: str, body: str) -> None:
    cache_io.put(conn, key, body)


def read(conn, key: str) -> str:
    if os.environ.get("STUDIO_OFFLINE") != "1":
        raise RuntimeError("online reads come from the cloud")
    row = cache_io.get(conn, key)
    if row is None:
        raise LookupError(key)
    return row[0]
