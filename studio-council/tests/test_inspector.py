"""Proof files are read from disk. A builder story is refused and is not stored."""

import hashlib

from orchestrator.db.release_store import verdicts
from tests.test_inbox_live import NOW, boot, call


def test_missing_proof_and_a_bad_hash_fail_and_the_story_is_dropped(tmp_path):
    studio, httpd, base = boot(tmp_path)
    try:
        proof = studio.context_root / "signup.txt"
        proof.write_text("signup failed\n")
        digest = hashlib.sha256(proof.read_bytes()).hexdigest()
        pack = {
            "items": [
                {"name": "signup", "passed": False, "proof": "signup.txt", "sha256": digest, "narrative": "I worked very hard"},
            ]
        }
        verdict = call(base, "POST", "/api/inspect", {"pack": pack, "signed_by": "inspector", "now": NOW})[1]
        assert verdict["verdict"] == "fail" and verdict["item"] == "signup"
        stored = verdicts(studio.unit.conn)[0]
        assert "worked very hard" not in stored["reasons"]
        assert "builder narrative refused" in stored["reasons"]
        empty = studio.context_root / "empty.txt"
        empty.write_text("")
        missing = call(base, "POST", "/api/inspect", {
            "pack": {"items": [{"name": "list", "passed": True, "proof": "empty.txt"}]},
            "signed_by": "inspector", "now": NOW,
        })[1]
        assert missing["verdict"] == "fail"
        proof.write_text("signup failed\n")
        mismatch = call(base, "POST", "/api/inspect", {
            "pack": {"items": [{"name": "signup", "passed": True, "proof": "signup.txt", "sha256": "0" * 64}]},
            "signed_by": "inspector", "now": NOW,
        })[1]
        assert mismatch["verdict"] == "fail"
        clean = call(base, "POST", "/api/inspect", {
            "pack": {"items": [{"name": "signup", "passed": True, "proof": "signup.txt", "sha256": digest}]},
            "signed_by": "inspector", "now": NOW,
        })[1]
        assert clean["verdict"] == "pass" and clean["item"] is None
    finally:
        httpd.shutdown()
