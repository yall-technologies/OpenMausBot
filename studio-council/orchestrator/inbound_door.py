"""One job: accept a signed inbound event or refuse it."""

import hashlib
import hmac

from orchestrator.db import inbound_io


def accept(conn, row: dict, signature: str, secret: str) -> int:
    digest = hmac.new(secret.encode(), row["payload"].encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(digest, signature):
        inbound_io.bump_refused(conn)
        return 401
    inbound_io.store(conn, row)
    return 200
