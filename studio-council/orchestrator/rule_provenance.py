"""One job: load only the rules that still point at the Owner's words."""

import json
from pathlib import Path

from orchestrator.db import mining_io

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "control" / "rules_seed.json"
MARKS = ("kind: stop", "kind: cap", "kind: owner_ask")


def seed_texts() -> list[str]:
    return json.loads(SEED.read_text())


def loaded(conn) -> list:
    return mining_io.loaded_rules(conn)


def unloaded(conn) -> list[str]:
    return [row["id"] for row in mining_io.unloaded_rules(conn)]


def stop_fires(conn, rule_id: str) -> bool:
    return any(row["id"] == rule_id for row in loaded(conn))


def run(conn, when: str) -> str:
    if when not in {"startup", "fix", "nightly"}:
        raise ValueError("rule provenance runs at startup, in the fix path, and nightly")
    return f"rule provenance {when} {len(unloaded(conn))}"


def install_seed(conn, said_at: str) -> list[str]:
    from orchestrator.db.ids import new_id
    from orchestrator.db.insert_ledger import insert_ledger
    from orchestrator.db.registry_io import insert_rule, rule_texts
    for text in seed_texts():
        ledger_id = new_id()
        insert_ledger(conn, ledger_id, "stops." + text, text, text, text, "principle", said_at)
        insert_rule(conn, new_id(), "K-B1", text, "stop", text, ledger_id)
    return rule_texts(conn)


def compile_lines(conn, lines: list[str], logged_at: str) -> list[str]:
    from orchestrator.db.ids import new_id
    from orchestrator.db.registry_io import insert_stripped
    kept = []
    for line in lines:
        lowered = f" {line.lower()} "
        if any(mark in lowered for mark in (" cap ", " stop ", "ask the owner")) and "ledger:" not in line:
            insert_stripped(conn, new_id(), line, logged_at)
            continue
        kept.append(line)
    return kept


def scan(root: Path) -> list[dict]:
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".json", ".txt", ".yaml", ".yml"}:
            continue
        for number, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
            lowered = f" {line.lower()} "
            if any(mark in lowered for mark in (" cap ", " stop ", "ask the owner")):
                kind = "owner_ask" if "ask the owner" in lowered else "cap" if " cap " in lowered else "stop"
                found.append({"file": str(path), "locator": str(number), "kind": kind, "text": line.strip()})
    return found


def register_scan(conn, found: list[dict]) -> int:
    from orchestrator.db.ids import new_id
    from orchestrator.db.registry_io import insert_rule
    for row in found:
        insert_rule(conn, new_id(), row["file"], row["locator"], row["kind"], row["text"], None)
    return len(found)


def mechanic(row: dict, registry: list[str]) -> dict:
    if not row.get("ask"):
        raise ValueError("a mechanic names the ask it serves")
    if row["text"] in registry:
        raise ValueError("a mechanic is not a registry row")
    return row


def blocked_addition(conn, target_path: str, diff: str) -> str | None:
    run(conn, "fix")
    from orchestrator.principle_suite import score
    if score()["passed"] != score()["total"]:
        return "the principle suite failed"
    added = [line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
    hits = [line.strip() for line in added if any(mark in line for mark in MARKS)]
    if not hits:
        return None
    covered = {row["file"] for row in loaded(conn)}
    if target_path in covered:
        return None
    return hits[0]
