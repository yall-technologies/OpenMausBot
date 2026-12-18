"""Split an oversized ask, continue a cut reply, and drop the lowest-ranked pack rows."""

CHAIR_LIMIT = 4096


def split_ask(schema_tokens: int) -> list[str]:
    if schema_tokens > int(CHAIR_LIMIT * 0.7):
        return ["intent", "milestones", "detail"]
    return ["ask"]


def take_reply(text: str, limit: int, continued: bool) -> dict:
    if len(text) >= limit and not continued:
        return {"text": text[:limit], "complete": False, "continue": True}
    return {"text": text, "complete": True, "continue": False}


def fit_pack(rows: list[dict], limit: int) -> list[dict]:
    kept = list(rows)
    while sum(row["tokens"] for row in kept) > limit and kept:
        lowest = min(range(len(kept)), key=lambda index: kept[index]["rank"])
        kept.pop(lowest)
    return kept
