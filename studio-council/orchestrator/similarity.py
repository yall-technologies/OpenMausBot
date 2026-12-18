"""Token overlap used as the local stand-in when no embed server is up."""

import re


def embed(text: str) -> dict[str, float]:
    return {token: 1.0 for token in re.findall(r"[a-z0-9]+", text.lower())}


def cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(left[key] * right[key] for key in left.keys() & right.keys())
    left_norm = sum(value * value for value in left.values()) ** 0.5
    right_norm = sum(value * value for value in right.values()) ** 0.5
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)
