"""Post an expired session token, then a token that is still valid."""

import json
import urllib.error
import urllib.request

from orchestrator.chaos import probe_session


def post(url: str, payload: dict) -> tuple[int, str]:
    data = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode(errors="replace")


def run(studio, base: str, now: str) -> dict:
    missing = post(base + "/api/session", {"token": "not-a-session", "now": now})
    if missing[0] != 401 or "the session is not valid" not in missing[1] or "Traceback" in missing[1]:
        raise RuntimeError(missing[1])
    result = probe_session(studio, base, now)
    if not result["recovered"] or result["status"] != "expired":
        raise RuntimeError(result["message"])
    return result
