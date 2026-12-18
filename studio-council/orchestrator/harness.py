"""Load one harness file per council. The daemon asks this loader for the names."""

import json
from pathlib import Path

REQUIRED = ("id", "role_cards", "context", "instruments", "checks", "done", "stuck", "specialists")
CHECK_FIELDS = ("id", "at", "command", "blind_spot", "covered_by")
ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "control" / "harness"


def council_names() -> list[str]:
    order = json.loads((HARNESS / "order.json").read_text())
    found = {path.stem for path in HARNESS.glob("*.json") if path.name != "order.json"}
    if set(order) != found:
        raise ValueError("harness files and the order list differ")
    return list(order)


def load_plugin(path: Path) -> dict:
    plugin = json.loads(path.read_text())
    missing = [field for field in REQUIRED if field not in plugin]
    if missing:
        raise ValueError(f"missing {missing[0]}")
    if not isinstance(plugin["checks"], list) or not plugin["checks"]:
        raise ValueError("checks")
    for check in plugin["checks"]:
        absent = [field for field in CHECK_FIELDS if field not in check]
        if absent:
            raise ValueError(f"missing {absent[0]}")
    return plugin


def load_all() -> dict[str, dict]:
    return {name: load_plugin(HARNESS / f"{name}.json") for name in council_names()}


def allow_instrument(bot: str, name: str, plugin: dict) -> bool:
    if bot in council_names():
        return False
    return name in plugin["instruments"]


def proof_ready(plugin: dict, rows: list[str]) -> bool:
    return set(plugin["done"]) <= set(rows)


def stuck(history: list[str], signature: str) -> bool:
    return history.count(signature) >= 2


def should_run(check: dict, step: str, ripple: list[str], council: str) -> bool:
    return check["at"] == step and council in ripple


def on_fail(times: int) -> str:
    if times < 1:
        raise ValueError("a failure has a count")
    if times == 1:
        return "return"
    return "andy"


def guard_write(bot: str, path: Path, temp: Path) -> None:
    if bot != "qa-exec":
        return
    resolved = path.resolve()
    root = temp.resolve()
    if resolved != root and root not in resolved.parents:
        raise PermissionError("qa-exec writes nowhere but temp")


def code_can_pass(topic: str) -> bool:
    return topic not in {"what was meant", "how it lands with a stranger", "taste"}


def reviewer_ok(worker: str, reviewer: str, sample_from: str) -> bool:
    if worker.split("-", 1)[0] == reviewer.split("-", 1)[0]:
        return False
    return sample_from == "reviewer"


BASE_CONTEXT = ("owner card", "conduct card", "situation view", "item brief", "fresh context")


def prepare_brief(plugin: dict, owner_card: str, conduct: str) -> dict:
    context = list(dict.fromkeys([*BASE_CONTEXT, *plugin["context"]]))
    return {
        "context": context,
        "role_cards": list(plugin["role_cards"]),
        "specialists": list(plugin["specialists"]),
        "owner_card": owner_card,
        "conduct": conduct,
    }


def require_base(brief: dict) -> None:
    missing = [name for name in BASE_CONTEXT if name not in brief.get("context", [])]
    if missing:
        raise ValueError(f"a brief needs {missing[0]}")


def accept_harness_change(conn, path: str) -> None:
    from orchestrator.db.improve_io import has_target
    if not path.startswith("control/harness/") or not path.endswith(".json"):
        raise ValueError("a harness change is one file under control/harness")
    if not has_target(conn, path):
        raise ValueError("a harness change goes through the fix path")


def tick_item(proof_id: str | None, worker: str, reviewer: str, verdict: str) -> None:
    if not proof_id:
        raise ValueError("an item cannot be ticked without proof")
    if reviewer == worker or verdict != "pass":
        raise ValueError("review by a role that is not the worker")


def screen_reply(*, raw: str, schema: dict, owner_words: str, answered: list[str], failures: int, matches: list[str], looked: str, diff_files: list[str], allowed_files: list[str]) -> dict:
    from orchestrator.conduct import PRINCIPLES
    from orchestrator.council_call import _read
    from orchestrator.reply_gate import check
    schema_error = _read(raw, schema)
    gate = check(raw, owner_words, answered, failures, matches, looked)
    diff_ok = set(diff_files) <= set(allowed_files)
    conduct_ok = len(PRINCIPLES) == 15
    return {
        "ok": schema_error is None and gate["ok"] and diff_ok and conduct_ok,
        "schema": schema_error,
        "gate": gate["ok"],
        "diff": diff_ok,
        "conduct": conduct_ok,
    }
