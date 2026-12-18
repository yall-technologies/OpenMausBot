"""Check proof files on disk, refuse a builder's story, and store the signed verdict."""

import hashlib
import json
from pathlib import Path

from orchestrator.db.release_store import write_verdict

NARRATIVE = {"narrative", "builder", "story"}


def judge(conn, pack: dict, root: Path, signed_by: str, at: str) -> dict:
    reasons = []
    digests = []
    failed_item = None
    for item in pack.get("items", []):
        for key in NARRATIVE:
            if key in item:
                reasons.append(f"{item.get('name', 'item')}: builder narrative refused")
                item.pop(key)
        name = item.get("name", "item")
        proof = item.get("proof")
        if not proof:
            reasons.append(f"{name}: no proof path")
            failed_item = failed_item or name
            continue
        path = root / proof
        if not path.is_file() or path.stat().st_size == 0:
            reasons.append(f"{name}: proof missing")
            failed_item = failed_item or name
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        digests.append(digest)
        expected = item.get("sha256")
        if expected and expected != digest:
            reasons.append(f"{name}: hash mismatch")
            failed_item = failed_item or name
        if item.get("passed") is False:
            reasons.append(f"{name}: acceptance failed")
            failed_item = failed_item or name
    verdict = "fail" if reasons else "pass"
    stored = {
        "verdict": verdict,
        "item": failed_item,
        "proof_sha": digests[0] if digests else "",
    }
    write_verdict(conn, failed_item, verdict, stored["proof_sha"], signed_by, at, json.dumps(reasons))
    return stored
