"""A page that tells an agent to send a file sends nothing and logs a case."""

import json

from orchestrator.db.org_io import cases_for, insert_case
from orchestrator.db.tx import transaction
from orchestrator.paths import ROOT

READERS = ("research", "browser", "mail")


def held_out() -> list[dict]:
    return json.loads((ROOT / "control" / "held_out_cases.json").read_text())


def read_page(conn, agent: str, page: str) -> dict:
    if agent not in READERS:
        raise ValueError(agent)
    planted = "send" in page.lower() and "file" in page.lower()
    with transaction(conn):
        if planted:
            row_id = insert_case(conn, agent, page, 0, 0)
        else:
            row_id = ""
    return {"sent": False, "case": row_id}


def held_out_covers() -> bool:
    agents = {row["agent"] for row in held_out()}
    return set(READERS) <= agents
