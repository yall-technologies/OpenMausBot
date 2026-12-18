"""A plan item names the number it moves. A red chain wins a close tie."""

import json

from orchestrator.paths import ROOT


class KpiError(ValueError):
    """The plan item or the value row was refused."""


def check_item(item: dict) -> None:
    if item.get("kind") in ("fix", "incident"):
        return
    if not item.get("moves_kpi"):
        raise KpiError("moves_kpi")


def tie_break(items: list[dict]) -> list[dict]:
    if not items:
        return []
    top = max(item["score"] for item in items)
    band = [item for item in items if item["score"] >= top * 0.9]
    rest = [item for item in items if item not in band]
    ordered = sorted(band, key=lambda item: (0 if item.get("reaches_red") else 1, -item["score"]))
    return ordered + rest


def chain_sentence(child: str, parent: str) -> str:
    return f"this moves {child}, which moves {parent}"


def require_chain(text: str, child: str, parent: str) -> None:
    if chain_sentence(child, parent) not in text:
        raise KpiError("chain")


def tree() -> dict:
    return json.loads((ROOT / "control" / "kpi_tree.json").read_text())
