"""Score a piece against workspaces and choose pending, ask, or create."""

from orchestrator.similarity import cosine, embed


def ordered(text: str, candidates: list[dict]) -> list[tuple[float, dict]]:
    vector = embed(text)
    scored = [(cosine(vector, embed(row.get("summary", ""))), row) for row in candidates]
    scored.sort(key=lambda pair: -pair[0])
    return scored


def rank(text: str, candidates: list[dict]) -> tuple[dict | None, float, float]:
    scored = ordered(text, candidates)
    if not scored:
        return None, 0.0, 0.0
    best_score, best = scored[0]
    second = scored[1][0] if len(scored) > 1 else 0.0
    return best, best_score, second


def decide(best: float, second: float, kind: str) -> str:
    gap = best - second
    if best >= 0.85 and gap >= 0.15:
        return "pending"
    if best < 0.60 and kind == "new_idea":
        return "create"
    return "ask"


def ask_text(first: str, second: str) -> str:
    return f"Is this for 1) {first} 2) {second} 3) something new? Reply 1, 2 or 3."


def matching_item(text: str, items: list[dict], floor: float = 0.90) -> tuple[dict | None, float]:
    vector = embed(text)
    best = None
    score = 0.0
    for item in items:
        value = cosine(vector, embed(item.get("text", "")))
        if value > score:
            best, score = item, value
    if best is not None and score >= floor:
        return best, score
    return None, score
