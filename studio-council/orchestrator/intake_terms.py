"""Map heard-as words before a split. The Owner's quote stays unchanged."""

import re


def map_heard(text: str, terms: list[tuple]) -> str:
    mapped = text
    ordered = sorted(terms, key=lambda term: len(term[0]), reverse=True)
    for heard, means, state in ordered:
        if state in {"unknown", "guessed"} or not means:
            continue
        mapped = re.sub(re.escape(heard), means, mapped, flags=re.IGNORECASE)
    return mapped
