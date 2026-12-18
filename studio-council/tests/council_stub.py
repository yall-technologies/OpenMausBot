"""One job: answer one local night-council port with a fixed reply."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class ReplyServer(ThreadingHTTPServer):
    def __init__(self, reply: str):
        self.reply = reply
        super().__init__(("127.0.0.1", 0), Handler)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        body = json.dumps({"choices": [{"message": {"content": self.server.reply}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args) -> None:
        return


def start(reply: dict) -> ReplyServer:
    server = ReplyServer(json.dumps(reply))
    import threading
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
