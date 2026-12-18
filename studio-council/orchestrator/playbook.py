"""One job: add playbook steps and refuse a rewrite that drops one."""

import json

from orchestrator.db import mining_io


class PlaybookRefused(Exception):
    pass


def rewrite(conn, signature: str, steps: list[str], now: str) -> None:
    row = mining_io.playbook(conn, signature)
    if row is None:
        raise PlaybookRefused("unknown playbook")
    current = json.loads(row["fix_steps"])
    if any(item not in steps for item in current):
        raise PlaybookRefused("a playbook rewrite that drops an item is refused")
    mining_io.set_playbook_steps(conn, signature, json.dumps(steps), now)
