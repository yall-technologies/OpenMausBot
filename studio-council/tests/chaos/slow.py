"""Time out a slow local upstream, then accept a fast one."""

import urllib.error
import urllib.request

from orchestrator.chaos import probe_slow


def short_timeout_fails() -> Exception:
    try:
        urllib.request.urlopen("http://127.0.0.1:9/", timeout=0.2)
    except (TimeoutError, urllib.error.URLError, OSError) as exc:
        return exc
    raise AssertionError("the short timeout did not fail")


def run() -> dict:
    witness = short_timeout_fails()
    if not isinstance(witness, (TimeoutError, urllib.error.URLError, OSError)):
        raise RuntimeError(type(witness).__name__)
    result = probe_slow()
    if not result["recovered"] or "Traceback" in result["message"]:
        raise RuntimeError(result["message"])
    if result["error_type"] != "TimeoutError":
        raise RuntimeError(result["error_type"])
    return result
