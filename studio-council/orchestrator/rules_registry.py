"""One job: the stops the registry is allowed to hold."""

from orchestrator.rule_provenance import seed_texts


def rows() -> tuple[str, ...]:
    found = tuple(seed_texts())
    if not found:
        raise ValueError("the registry is empty")
    if len(found) != len(set(found)):
        raise ValueError("the registry lists a stop twice")
    return found


def holds(text: str) -> bool:
    if not text.strip():
        raise ValueError("a registry lookup needs the stop text")
    return text in rows()
