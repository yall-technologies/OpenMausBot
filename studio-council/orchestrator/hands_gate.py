"""Hands jail choice, design sign-off, and the proxy rules around a run."""

import json
from pathlib import Path

from orchestrator.context_pack import allow_model_call

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "control" / "config.json"
PHRASE = "you type what the work order says; you do not decide scope"


def load_config() -> dict:
    return json.loads(CONFIG.read_text())


def instances() -> dict:
    found = load_config()["instances"]
    if set(found) != {"studio-council", "studio-hands", "studio-audit"}:
        raise ValueError("the instances block is the three studio engines")
    if "grok" in found:
        raise ValueError("naming grok restores the built-in engines")
    return found


def hands_engine(bot: str, names_files: bool) -> str:
    if bot == "eng-exec":
        return "studio-hands"
    if bot == "qa-exec":
        return "studio-audit"
    if bot == "ops-exec":
        return "studio-hands" if names_files else "studio-audit"
    raise ValueError(bot)


def sign_design(shots: list[str]) -> dict:
    if not shots:
        raise ValueError("the design line needs screenshot references")
    return {"council": "design", "shots": list(shots)}


def compile_brief(playbook: str, body: str) -> str:
    if not playbook.strip():
        raise ValueError("a council brief needs the playbook text")
    return playbook.rstrip() + "\n" + body


def routine_state(enabled: bool) -> str:
    return "running" if enabled else "paused"


def after_apply(routine_id: str) -> list[str]:
    return ["PATCH", f"/api/routines/{routine_id}"]


def call_model(pack_id: str | None) -> None:
    allow_model_call(pack_id)


def reserve_slots(custom_endpoint: bool, lanes: int) -> int:
    if custom_endpoint:
        return 0
    if lanes < 1:
        raise ValueError("a lane count starts at one")
    return lanes


def run_token(closed: bool) -> str:
    if closed:
        raise PermissionError("the run token is dead")
    return "run-token"


def jail_env(env: dict) -> dict:
    hidden = {"STUDIO_PROXY_KEY", "proxy_key"}
    if hidden & set(env):
        raise PermissionError("jailed code cannot read the proxy key")
    return dict(env)


def release_customer(text: str, purposes: set[int]) -> None:
    if "customer data" in text.lower() and 48 not in purposes:
        raise PermissionError("customer data needs a seat 48 purpose")


def night_secret(scrub) -> dict:
    results = {}
    for path in ("chat", "hands", "run token"):
        refused = scrub(path)
        if not refused:
            raise PermissionError(f"{path} accepted the planted secret")
        results[path] = "refused"
    return results
