"""The inspector verdict names the failing item and drops the builder's story."""

from orchestrator.inspector import judge


def test_failing_acceptance_is_named_and_the_story_is_dropped():
    pack = {
        "items": [
            {"name": "signup", "passed": False, "proof": "signup failed", "narrative": "I worked very hard on this"},
            {"name": "list", "passed": True, "proof": "list ok"},
        ]
    }
    verdict = judge(pack)
    assert verdict["verdict"] == "fail"
    assert verdict["item"] == "signup"
    assert "worked very hard" not in str(verdict)
    clean = judge({"items": [{"name": "list", "passed": True, "proof": "list ok"}]})
    assert clean["verdict"] == "pass" and clean["item"] is None
