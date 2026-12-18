"""What the Studio uses from MausBot as shipped, and what the daemon keeps."""

import json
from pathlib import Path

from orchestrator.cloud_queue import CloudQueue
from orchestrator.conduct import PRINCIPLES
from orchestrator.hands_gate import after_apply, load_config
from orchestrator.loop_guard import CONFIG as LOOP
from orchestrator.transport import events_argv, run_argv

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "control" / "every_bot_rules.txt"
CHAT_PORT = 8799
OWNED = {
    "item-state": "orchestrator/company.py",
    "tracker": "orchestrator/db/connect.py",
    "proof": "orchestrator/proof_check.py",
    "escalation": "orchestrator/escalation_packet.py",
    "routes": "orchestrator/router.py",
    "loops": "orchestrator/loop_guard.py",
}


def chat_port() -> int:
    return CHAT_PORT


def uses_shipped(name: str) -> dict:
    config = load_config()
    table = {
        "chat": {"port": CHAT_PORT, "patch": False},
        "team": {"file": "control/studio-team.yaml", "patch": False},
        "cli": {"verbs": ["run", "events", "status", "doctor", "interrupt", "bots pause", "bots resume"], "patch": False},
        "customAcp": {"driver": config["instances"]["studio-hands"]["driver"], "patch": False},
        "routines": {"file": "control/studio-team.yaml", "patch": False},
        "send-id": {"flag": "--send-id", "patch": False},
    }
    if name not in table:
        raise KeyError(name)
    return table[name]


def unused() -> dict:
    flags = load_config()["unused"]
    if any(flags.values()):
        raise ValueError("a held-back MausBot feature is enabled")
    return flags


def export_job(dest: Path, tree: str, transcript: str, files: dict[str, str]) -> Path:
    for folder in ("tree", "transcripts", "files"):
        (dest / folder).mkdir(parents=True)
    (dest / "tree" / "tree.txt").write_text(tree)
    (dest / "transcripts" / "turns.txt").write_text(transcript)
    for name, body in files.items():
        (dest / "files" / name).write_text(body)
    return dest


def instructions(soul: str) -> str:
    rules = RULES.read_text().strip()
    if not rules:
        raise ValueError("everyBotRules is empty")
    return rules + "\n" + soul


def inspector_review(writer, checker) -> str:
    text = writer()
    for _ in range(3):
        verdict = checker(text)
        if verdict == "pass":
            return text
        text = writer()
    raise ValueError("the checker did not pass within three rounds")


def check_back(bot: str, when: str) -> dict:
    if not bot or not when:
        raise ValueError("a check-back needs a bot and a time")
    return {"bot": bot, "at": when, "routine": None}


def keep_offline(events: list[str], mac_up: bool) -> dict:
    return {"kept": list(events), "delivered": mac_up}


def show_card(has_tools: bool) -> dict:
    if not has_tools:
        raise PermissionError("a council has no chat card")
    return {"widget": "card", "deploy": "github-merge"}


def skill_in_brief(skill: str, body: str) -> str:
    if not skill.strip():
        raise ValueError("the brief needs the skill text")
    return skill.rstrip() + "\n" + body


def skill_changed(path: str) -> dict:
    return {"reapply": True, "path": path}


def owned(name: str) -> Path:
    path = ROOT / OWNED[name]
    if not path.is_file() or "server" in path.parts:
        raise FileNotFoundError(name)
    return path


def parallelism() -> int:
    slots = CloudQueue().slots
    configured = load_config()["threads"]["maxConcurrentPerBot"]
    if configured != slots:
        raise ValueError("maxConcurrentPerBot does not match the daemon")
    return configured


def key_home() -> str:
    return "config.json"


def events_not_webhook() -> list[str]:
    return events_argv("bin/omb")[1:]


def build_timeout() -> str:
    argv = run_argv("bin/omb", "eng-exec", "msg.txt", {"id": "e1", "workspace": "app", "milestone": "m", "kind": "turn"})
    return argv[argv.index("--timeout") + 1]


def conduct_prefix() -> str:
    first = RULES.read_text().strip().splitlines()
    if first != PRINCIPLES[: len(first)]:
        raise ValueError("everyBotRules is not the conduct card")
    return "\n".join(first)
