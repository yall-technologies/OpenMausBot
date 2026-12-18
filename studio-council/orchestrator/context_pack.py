"""Build a context pack from rows already stored. No model call."""


def build(thread: list[str], other: list[str], recall: list[str]) -> dict:
    entries = thread[-30:] + other + recall[:5]
    tokens = sum(len(entry.split()) for entry in entries)
    if tokens > 2000:
        raise ValueError("pack over 2000 tokens")
    return {"entries": entries, "tokens": tokens, "ids": [f"e{i}" for i in range(len(entries))]}


def allow_model_call(pack_id: str | None) -> None:
    if not pack_id:
        raise PermissionError("no pack row")
