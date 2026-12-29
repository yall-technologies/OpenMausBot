"""Queue one message for a council and read back what came of it."""

import hashlib
import json
from pathlib import Path

from orchestrator.bot_route import COUNCILS
from orchestrator.db.database_file import database_file
from orchestrator.db.event_io import event_state, insert_intake
from orchestrator.db.ids import new_id
from orchestrator.studio_home import stamp

MAX_CHARS = 100_000


def queue_intake(conn, bot: str, text: str) -> str:
    if bot not in COUNCILS:
        raise ValueError(f"unknown council {bot}")
    text = text.strip()
    if not text:
        raise ValueError("the message is empty")
    if len(text) > MAX_CHARS:
        raise ValueError("the message is too long")
    database = database_file(conn)
    if not database:
        raise ValueError("intake needs a tracker file")
    event_id = new_id()
    folder = Path(database).parent / "payloads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{event_id}.txt"
    raw = text.encode()
    path.write_bytes(raw)
    insert_intake(conn, event_id, bot, str(path), hashlib.sha256(raw).hexdigest(), stamp())
    return event_id


def read_result(path: str | None) -> str:
    if not path or not Path(path).is_file():
        return ""
    return json.loads(Path(path).read_text()).get("reply", "")


def outcome(conn, event_id: str) -> dict:
    state = event_state(conn, event_id)
    return {"event": event_id, **state, "reply": read_result(state["result_path"])}
