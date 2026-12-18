"""Ask a local upstream that returns 502, then one that returns 200."""

import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from orchestrator.chaos import probe_third_party


def refused_port_fails() -> urllib.error.URLError:
    try:
        urllib.request.urlopen("http://127.0.0.1:9/", timeout=0.5)
    except urllib.error.URLError as exc:
        return exc
    raise AssertionError("a closed port accepted the request")


def run() -> dict:
    refused_port_fails()
    server = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    server.server_close()
    result = probe_third_party()
    if not result["recovered"] or result["error_type"] != "HTTPError":
        raise RuntimeError(result["message"])
    if "Traceback" in result["message"]:
        raise RuntimeError("traceback leaked")
    return result
