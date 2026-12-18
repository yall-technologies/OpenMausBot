"""Measure context size and JSON-schema behaviour over HTTP."""

import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from orchestrator.cloud_seats import MODELS


class ProbeError(ValueError):
    """The probe could not measure a model."""


def guard_base(base_url: str) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost"):
        raise PermissionError("model probes stay on loopback")
    return base_url.rstrip("/")


def _post(base_url: str, payload: dict) -> tuple[int, str]:
    raw = json.dumps(payload).encode()
    request = Request(
        base_url + "/v1/chat/completions",
        data=raw,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, response.read().decode()
    except HTTPError as exc:
        return exc.code, exc.read().decode()
    except URLError as exc:
        raise ProbeError(str(exc.reason)) from exc


def _accepts(base_url: str, model: str, words: int) -> bool:
    status, _body = _post(base_url, {
        "model": model,
        "messages": [{"role": "user", "content": " ".join(["tok"] * words)}],
    })
    return status == 200


def context_size(base_url: str, model: str) -> int:
    if not _accepts(base_url, model, 1):
        raise ProbeError(f"{model} rejected a one-word probe")
    lo, hi = 1, 2
    while hi <= 20000 and _accepts(base_url, model, hi):
        lo = hi
        hi *= 2
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if _accepts(base_url, model, mid):
            lo = mid
        else:
            hi = mid
    return lo


def json_schema_ok(base_url: str, model: str) -> bool:
    status, body = _post(base_url, {
        "model": model,
        "messages": [{"role": "user", "content": "Reply with the JSON only."}],
        "response_format": {"type": "json_schema", "schema": {"type": "object"}},
    })
    if status != 200:
        return False
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return False
    content = parsed.get("choices", [{}])[0].get("message", {}).get("content", body)
    try:
        json.loads(content)
    except json.JSONDecodeError:
        return False
    return True


def probe_models(base_url: str, models: tuple[str, ...] = MODELS) -> dict:
    base = guard_base(base_url)
    notes = {}
    for model in models:
        size = context_size(base, model)
        follows = json_schema_ok(base, model)
        notes[model] = {
            "context_tokens": size,
            "json_schema": follows,
            "instructions": "after" if size < 64 or not follows else "before",
            "habits": [] if follows else ["breaks JSON"],
        }
    return notes


def write_notes(path: Path, notes: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(notes, indent=2) + "\n")


def apply_notes(text: str, note: dict, constraints: str) -> str:
    rendered = text
    if note.get("instructions") == "after":
        rendered += f"\n## Instructions again\n{constraints.strip()}\n"
    if note.get("json_schema") is False:
        rendered += '\n## Filled example\n{"goal":"one sentence","acceptance":["check one","check two","check three"]}\n'
    return rendered
