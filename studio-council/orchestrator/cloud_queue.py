"""One waiting line for cloud calls. A want above the slot count waits."""

import base64
import hashlib
import threading

from orchestrator.db.ids import new_id
from orchestrator.db.insert_outbound import insert_outbound
from orchestrator.router import pick

BANDS = ("owner_wait", "hands_blocked", "plan", "other")


class CloudQueue:
    def __init__(self, slots: int = 3):
        if slots < 1:
            raise ValueError("plan_slots must be at least 1")
        self.slots = slots
        self._in_flight = 0
        self.max_in_flight = 0
        self.rejected = 0
        self._cv = threading.Condition()

    def run(self, work):
        with self._cv:
            while self._in_flight >= self.slots:
                self._cv.wait()
            self._in_flight += 1
            self.max_in_flight = max(self.max_in_flight, self._in_flight)
        try:
            return work()
        finally:
            with self._cv:
                self._in_flight -= 1
                self._cv.notify()


def band_order(wants: list[dict]) -> list[dict]:
    return sorted(wants, key=lambda want: (BANDS.index(want["band"]), want["at"]))


def scrub(payload: str, secrets: list[str]) -> None:
    folded = payload.lower()
    for secret in secrets:
        if not secret:
            continue
        encoded = base64.b64encode(secret.encode()).decode().lower()
        if secret.lower() in folded or encoded in folded:
            raise PermissionError("secret refused")


def hands_call(conn, cell: list[dict], payload: str, secrets: list[str], *, council: str = "engineering") -> dict:
    scrub(payload, secrets)
    cloud = {row["model"] for row in cell}
    choice = pick(cell, risk="low", needs_vision=False, cloud_up=cloud, council=council, offline=False, index=1)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    insert_outbound(conn, new_id(), digest, len(payload), choice["model"], "sent")
    return {"model": choice["model"], "used": choice["model"]}
