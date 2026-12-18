"""One job: put recalled rows in a brief without passing 2,400 tokens."""

LIMIT = 2400


def pack(rows: list[str], limit: int = LIMIT) -> str:
    kept = []
    used = 0
    for row in rows:
        cost = max(1, len(row) // 4)
        if used + cost > limit:
            break
        kept.append(row)
        used += cost
    return "\n".join(kept)
