"""Render Mission Control from the live tracker. The page listens on 127.0.0.1 only."""

from pathlib import Path

from orchestrator.server import UI, make_server

PAGE = UI / "index.html"


def render(studio) -> bytes:
    html = PAGE.read_text()
    gates = "".join(f"<li>{row['command']} ({row['exit_code']})</li>" for row in studio.control.gate_runs())
    paused = studio.control.control("paused") or "0"
    return html.replace("<!--GATES-->", gates or "<li>No gate runs yet.</li>").replace("<!--PAUSED-->", paused).encode()


def main() -> None:
    raise SystemExit("start Mission Control with python -m orchestrator.cli serve --port 8811")


if __name__ == "__main__":
    main()
