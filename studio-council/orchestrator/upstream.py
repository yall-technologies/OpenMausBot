"""Send one request to a cloud model through the shared queue."""

import json
import random
import time
import urllib.error
import urllib.request

from orchestrator.cloud_queue import CloudQueue, scrub
from orchestrator.cloud_seats import key_for_model, secret_values, url_for_model

RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}
TIMEOUT = 240


class UpstreamError(RuntimeError):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


def redact(text: str, secrets: list[str]) -> str:
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[redacted]")
    return text


class Upstream:
    def __init__(self, env: dict[str, str], slots: int = 3, tries: int = 3, pause: float = 1.0, log=None):
        self.env = env
        self.queue = CloudQueue(slots)
        self.tries = tries
        self.pause = pause
        self.secrets = [secret for secret in secret_values(env) if len(secret) >= 8]
        self.log = log or (lambda *_args: None)

    def open(self, model: str, body: dict, *, hands: bool = False):
        raw = json.dumps(body).encode()
        scrub(raw.decode(), self.secrets)
        request = urllib.request.Request(
            url_for_model(model, self.env), data=raw,
            headers={"authorization": f"Bearer {key_for_model(model, self.env, hands=hands)}", "content-type": "application/json"},
        )
        try:
            return urllib.request.urlopen(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as exc:
            detail = redact(exc.read(2000).decode(errors="replace"), self.secrets)
            raise UpstreamError(exc.code, f"{model} answered HTTP {exc.code}: {_detail(detail)}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            raise UpstreamError(504, f"{model} could not be reached: {type(exc).__name__}") from None

    def complete(self, model: str, body: dict) -> dict:
        for attempt in range(1, self.tries + 1):
            try:
                reply = self.queue.run(lambda: self._read(model, body))
            except UpstreamError as exc:
                self.log(model, body, f"http {exc.status}")
                if exc.status not in RETRY_STATUS or attempt == self.tries:
                    raise
                time.sleep(self.pause * attempt * (0.5 + random.random()))
                continue
            self.log(model, body, "ok")
            return reply
        raise UpstreamError(504, f"{model} did not answer")

    def _read(self, model: str, body: dict) -> dict:
        response = self.open(model, body)
        try:
            with response:
                return json.load(response)
        except (json.JSONDecodeError, TimeoutError, OSError) as exc:
            raise UpstreamError(502, f"{model} sent an unreadable reply: {type(exc).__name__}") from None


def _detail(text: str) -> str:
    try:
        error = json.loads(text).get("error")
    except (json.JSONDecodeError, AttributeError):
        return text.strip()[:300]
    if isinstance(error, dict):
        error = error.get("message")
    return str(error or text)[:300]


def reply_text(reply: dict) -> tuple[str, str]:
    choices = reply.get("choices") or []
    if not choices:
        raise UpstreamError(502, "the model returned no choices")
    message = choices[0].get("message") or {}
    content = message.get("content")
    return (content if isinstance(content, str) else ""), str(choices[0].get("finish_reason") or "")
