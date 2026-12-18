"""One job: put three accepted examples on a local brief once fifty pairs exist."""


def _overlap(query: str, text: str) -> float:
    left = set(query.lower().split())
    if not left:
        return 0.0
    right = set(text.lower().split())
    return len(left & right) / len(left)


def closest(query: str, accepted: list[dict]) -> list[dict]:
    return sorted(accepted, key=lambda row: _overlap(query, row["text"]), reverse=True)[:3]


def brief(query: str, accepted: list[dict], *, with_score: float, without_score: float) -> str:
    if len(accepted) < 50 or with_score <= without_score:
        return query
    lines = [query]
    for row in closest(query, accepted):
        lines.append(row["text"])
    return "\n".join(lines)


def serve(kind: str) -> None:
    if kind == "decide":
        raise ValueError("a local adapter never decides")
