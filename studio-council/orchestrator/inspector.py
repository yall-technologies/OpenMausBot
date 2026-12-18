"""The inspector reads the evidence pack. A builder's story is not part of the verdict."""


def judge(pack: dict) -> dict:
    failed = [item["name"] for item in pack.get("items", []) if not item.get("passed")]
    proofs = [item.get("proof") for item in pack.get("items", []) if item.get("proof")]
    verdict = {
        "verdict": "fail" if failed else "pass",
        "item": failed[0] if failed else None,
        "proofs": proofs,
    }
    return verdict
