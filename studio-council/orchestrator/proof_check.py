"""A tick needs a proof id. A contradiction is spec_conflict, not a pass."""


def tick(proof_id: str | None) -> None:
    if not proof_id:
        raise ValueError("a tick needs a proof_id")


def work_outcome(spec_line: str, test_line: str) -> str:
    if spec_line.strip() and test_line.strip() and spec_line.strip() != test_line.strip():
        return "spec_conflict"
    return "pass"
