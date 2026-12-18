"""One job: confirm a spoken name that is not an exact workspace name."""


def _distance(left: str, right: str) -> int:
    if abs(len(left) - len(right)) > 2:
        return 3
    previous = list(range(len(right) + 1))
    for i, ch in enumerate(left, 1):
        current = [i]
        for j, other in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ch != other)))
        previous = current
    return previous[-1]


def confirm(spoken: str, names: list[str]) -> str | None:
    folded = spoken.strip().lower()
    if any(name.lower() == folded for name in names):
        return None
    close = [name for name in names if _distance(folded, name.lower()) <= 2]
    if not close:
        return None
    return f"Did you mean {close[0]}?"


def act(spoken: str, names: list[str]) -> dict:
    question = confirm(spoken, names)
    if question:
        return {"confirm": question, "action": None}
    return {"confirm": None, "action": spoken}
