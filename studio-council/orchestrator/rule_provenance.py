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


def blocked_addition(conn, target_path: str, diff: str) -> str | None:
    added = [line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
    hits = [line.strip() for line in added if any(mark in line for mark in MARKS)]
    if not hits:
        return None
    covered = {row["file"] for row in loaded(conn)}
    if target_path in covered:
        return None
    return hits[0]
