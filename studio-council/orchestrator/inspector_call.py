"""One inspector call. The verdict comes from the pack, not from a builder's story."""

from pathlib import Path

from orchestrator.inspector import judge


def call(conn, pack: dict, root: Path, signed_by: str, at: str) -> dict:
    verdict = judge(conn, pack, root, signed_by, at)
    verdict["narrative"] = ""
    return verdict
