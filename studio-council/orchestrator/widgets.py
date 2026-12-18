"""Studio widgets render only when STUDIO_UI is on. Off leaves the host unchanged."""

from importlib import import_module

from orchestrator.db.mission_store import answer_widget, widget_answer

NAMES = ("stage", "yes_no", "telemetry", "ripple")


def show(item: dict, switch: str) -> list[dict]:
    if switch != "1":
        return []
    shown = []
    for name in NAMES:
        module = import_module(f"mausbot_ui.{name}")
        shown.append(module.show(item))
    return shown


def answer(conn, item_id: str, choice: str) -> str:
    if choice not in {"yes", "no"}:
        raise ValueError("answer yes or no")
    answer_widget(conn, item_id, choice)
    return widget_answer(conn, item_id)


def missing_files(root) -> list[str]:
    folder = root / "mausbot_ui"
    return [name for name in NAMES if not (folder / f"{name}.py").is_file()]
