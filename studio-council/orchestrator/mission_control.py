"""Render Mission Control from the live tracker. The page listens on 127.0.0.1 only."""

from orchestrator.db.unit import Unit, open_readonly
from orchestrator.mission_board import board, fragment
from orchestrator.server import UI

PAGE = UI / "index.html"


def render(studio, item_id: str | None = None) -> bytes:
    html = PAGE.read_text()
    data = board(studio, item_id)
    gates = "".join(f"<li>{row['command']} ({row['exit_code']})</li>" for row in data["gates"])
    paused = data["header"]["paused"]
    return (
        html.replace("<!--GATES-->", gates or "<li>No gate runs yet.</li>")
        .replace("<!--PAUSED-->", paused)
        .replace("<!--BOARD-->", fragment(data))
        .encode()
    )


def render_offline(db_path, item_id: str | None = None) -> bytes:
    from orchestrator.studio import Studio
    conn = open_readonly(db_path)
    try:
        studio = Studio.__new__(Studio)
        studio.unit = Unit(conn)
        studio.db_path = db_path
        from orchestrator.db.control_store import ControlStore
        from orchestrator.db.inbox_store import InboxStore
        from orchestrator.db.loop_store import LoopStore
        studio.control = ControlStore(studio.unit)
        studio.inbox = InboxStore(studio.unit)
        studio.loops = LoopStore(studio.unit)
        studio.loop_rows = []
        from orchestrator.db.mission_store import assert_readonly
        assert_readonly(conn)
        return render(studio, item_id)
    finally:
        conn.close()


def main() -> None:
    raise SystemExit("start Mission Control with python -m orchestrator.cli serve --port 8811")


if __name__ == "__main__":
    main()
