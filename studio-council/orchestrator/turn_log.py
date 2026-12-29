"""Keep each council turn in tracker.db and one line per turn in the proxy log."""

import hashlib
import json
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from orchestrator.council.grounding import ground
from orchestrator.db import council_turn_io
from orchestrator.db.connect import connect
from orchestrator.db.ids import new_id
from orchestrator.db.insert_debate import insert_effect, insert_positions
from orchestrator.db.insert_outbound import insert_outbound
from orchestrator.db.pack_io import insert_grounding
from orchestrator.db.turn_stage_store import write_stage
from orchestrator.studio_home import stamp
from orchestrator.upstream import redact


class TurnLog:
    def __init__(self, db: Path | None, log_path: Path | None, secrets: list[str]):
        self.db = db
        self.log_path = log_path
        self.secrets = secrets
        self._lock = threading.Lock()
        self._started: dict[str, tuple[str, float]] = {}

    @contextmanager
    def _conn(self):
        conn = connect(self.db)
        try:
            yield conn
        finally:
            conn.close()

    def clean(self, text: str) -> str:
        return redact(text, self.secrets)

    def line(self, **fields) -> None:
        text = self.clean(json.dumps({"at": stamp(), **fields}))
        with self._lock:
            print(text, file=sys.stderr, flush=True)
            if self.log_path:
                with self.log_path.open("a") as handle:
                    handle.write(text + "\n")

    def start(self, turn_id: str, council: str, thread_id: str | None, now: str) -> None:
        self._started[turn_id] = (council, time.monotonic())
        if self.db:
            with self._conn() as conn:
                council_turn_io.start_turn(conn, turn_id, council, thread_id, now)
        self.line(event="turn.start", turn=turn_id, council=council, thread=thread_id)

    def ground(self, council: str, messages: list[dict], turn_id: str, now: str) -> dict:
        if not self.db:
            return ground(None, council, messages, turn_id, now)
        with self._conn() as conn:
            return ground(conn, council, messages, turn_id, now)

    def stage(self, turn_id: str, stage: int) -> None:
        if self.db:
            with self._conn() as conn:
                council_turn_io.set_stage(conn, turn_id, stage)

    def called(self, turn_id: str, prompt: int, completion: int) -> None:
        if self.db:
            with self._conn() as conn:
                council_turn_io.add_call(conn, turn_id, prompt, completion)

    def record(self, turn_id: str, row: dict) -> None:
        if self.db:
            seat = "ground" if row["seat"] == "grounding" else row["seat"]
            with self._conn() as conn:
                if row.get("replaces"):
                    council_turn_io.replace_stage(conn, turn_id, int(row["stage"]), seat, self.clean(row["text"]), row["tries"])
                    return
                write_stage(conn, turn_id, int(row["stage"]), seat, row["model"], self.clean(row["text"]), "valid", None, row["tries"])

    def outbound(self, model: str, body: dict, result: str) -> None:
        if self.db:
            raw = json.dumps(body).encode()
            with self._conn() as conn:
                insert_outbound(conn, new_id(), hashlib.sha256(raw).hexdigest(), len(raw), model, result)

    def finish(self, turn_id: str, council: str, pack_id: str, result: dict) -> None:
        now = stamp()
        gate = result["gate"]
        if self.db:
            with self._conn() as conn:
                failed = gate.split(":", 1)[1] if gate.startswith("flagged:") else None
                insert_grounding(conn, new_id(), pack_id, now, gate, failed, int("?" in result["answer"]))
                changed = 0
                for seat, first in result["positions"].items():
                    later = result["revised"][seat]
                    changed += first != later
                    insert_positions(conn, turn_id, council, seat, self.clean(first), self.clean(later))
                insert_effect(conn, turn_id, council, "chat", int(changed > 0), int(bool(result["kept"])), 0)
                council_turn_io.finish_turn(conn, turn_id, "done", now, gate=gate)
        stages = [{"stage": row["stage"], "seat": row["seat"], "model": row["model"], "valid": row["valid"]} for row in result["records"]]
        self.line(event="turn.done", turn=turn_id, council=council, seconds=self._seconds(turn_id), gate=gate, stages=stages)

    def fail(self, turn_id: str, exc: Exception) -> None:
        error = self.clean(str(exc) or type(exc).__name__)[:500]
        if self.db:
            with self._conn() as conn:
                council_turn_io.finish_turn(conn, turn_id, "failed", stamp(), error=error)
        council = self._started.get(turn_id, ("", 0))[0]
        self.line(event="turn.failed", turn=turn_id, council=council, seconds=self._seconds(turn_id), error=error)

    def _seconds(self, turn_id: str) -> float:
        _council, began = self._started.pop(turn_id, ("", time.monotonic()))
        return round(time.monotonic() - began, 1)
