"""Build Andy's state from rows, and refuse a worker result that pastes a diff."""

from orchestrator.conduct import card as conduct_card

LIMIT = 300


def build_state(rows: dict) -> str:
    parts = [
        rows["owner_card"],
        conduct_card(),
        "Open: " + "; ".join(f"{item['id']} {item['owner']} {item['status']}" for item in rows["open_items"]),
        "Blocked: " + rows["blocked"],
        "Handoff: " + rows["handoff"],
        "Next: " + rows["next_decision"],
    ]
    text = "\n".join(parts)
    if len(text.split()) > 1500:
        raise ValueError("Andy state is over 1500 tokens")
    return text


def accept_result(result: dict) -> dict:
    changed = result.get("changed", "")
    if "diff --git" in changed or changed.startswith("@@"):
        raise ValueError("re-request as references")
    if len(changed.split()) > LIMIT:
        raise ValueError("worker result is over the limit")
    learned = result.get("learned", [])
    if len(learned) > 3:
        raise ValueError("at most three learned lines")
    return {
        "outcome": result["outcome"],
        "proof_ids": list(result.get("proof_ids", [])),
        "changed": changed,
        "learned": learned,
        "open": result.get("open", ""),
    }
