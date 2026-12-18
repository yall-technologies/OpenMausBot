"""Stop a hands bot that repeats one failing command. Other daemon turns stay open."""

import json
from pathlib import Path

CONFIG = json.loads(Path(__file__).resolve().parents[1].joinpath("control", "loop_guard.json").read_text())


def enabled(bot: str, *, daemon_started: bool) -> bool:
    if bot in CONFIG["hands"]:
        return bool(CONFIG["enabled"])
    if daemon_started:
        return bool(CONFIG["daemonDefault"])
    return False


def observe(bot: str, failures: int, *, daemon_started: bool) -> str:
    if failures < 0:
        raise ValueError("failures count from zero")
    if not enabled(bot, daemon_started=daemon_started):
        return "run"
    if failures >= CONFIG["stopAt"]:
        return "stop"
    if failures >= CONFIG["steerAt"]:
        return "steer"
    return "run"
