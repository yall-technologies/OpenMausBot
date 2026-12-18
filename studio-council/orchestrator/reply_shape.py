"""The fields a reply must carry, and the question it is allowed to ask."""

CITE_KINDS = ("pack", "tracker", "ledger", "state", "file")


def require_cites(reply: dict, claims: int) -> None:
    cites = reply.get("cites")
    if not isinstance(cites, list) or len(cites) != claims or any(not item for item in cites):
        raise ValueError("a past claim needs a cite id")


def require_refs(reply: dict) -> None:
    for ref in reply.get("refs") or []:
        if not {"phrase", "resolved_to", "candidates"} <= set(ref):
            raise ValueError("a ref needs phrase, resolved_to and candidates")


def require_action(reply: dict, events: set[str]) -> None:
    text = reply.get("text", "").lower()
    if "on it" in text or text.strip() == "done" or text.endswith(" done"):
        if reply.get("action_id") not in events:
            raise ValueError("on it or done needs an event id")


def require_searched(reply: dict) -> None:
    text = reply.get("text", "").lower()
    if "not found" not in text and "found nothing" not in text:
        return
    rows = reply.get("searched") or []
    if not rows or any(not {"source", "query", "hits"} <= set(row) for row in rows):
        raise ValueError("a not-found reply needs searched rows")


def accept_cite(kind: str, value: str) -> None:
    if kind not in CITE_KINDS or not value:
        raise ValueError("cite kind is not allowed")


def guess_ref(ref: dict) -> None:
    if len(ref.get("candidates") or []) >= 2 and ref.get("resolved_to") and not ref.get("deciding_id"):
        raise ValueError("a guess needs the deciding id")


def vague(reply: str, candidates: list[str], answered: list[str]) -> str | None:
    questions = reply.count("?")
    lower = reply.lower()
    if questions > 1:
        return "vague"
    if questions == 1 and candidates and not any(name.lower() in lower for name in candidates):
        return "vague"
    if questions == 1 and any(item.lower() in lower for item in answered):
        return "vague"
    return None


def ask(candidates: list[str], places: list[str], phrase: str) -> str:
    if len(candidates) >= 4:
        return "Do you mean " + ", ".join(candidates[:3]) + "?"
    if len(candidates) >= 2:
        return "Do you mean " + " or ".join(candidates) + "?"
    return f"I looked in {', '.join(places)} and found nothing called {phrase}. Is it a new idea, or does it go by another name?"


def clear_pieces(pieces: list[dict]) -> dict:
    return {
        "started": [piece for piece in pieces if piece["clear"]],
        "waiting": [piece for piece in pieces if not piece["clear"]],
    }


def distance(left: str, right: str) -> int:
    if abs(len(left) - len(right)) > 2:
        return 3
    previous = list(range(len(right) + 1))
    for index, letter in enumerate(left, 1):
        current = [index]
        for column, other in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[column] + 1, previous[column - 1] + (letter != other)))
        previous = current
    return previous[-1]


def confirm_name(spoken: str, names: list[str]) -> str | None:
    if spoken in names:
        return None
    near = [name for name in names if 0 < distance(spoken, name) <= 2]
    if not near:
        return None
    return f"Did you mean {near[0]}?"


def before_work(spoken: str, names: list[str], pieces: list[str]) -> dict:
    question = confirm_name(spoken, names)
    if question:
        return {"question": question, "started": []}
    return {"question": None, "started": list(pieces)}


def straight_line(replies: int, bluffs: int, questions: int, repeated: int) -> str:
    return f"11 STRAIGHT ANSWERS {replies} / {bluffs} / {questions} / {repeated}"


def needs_reaudit(replies: int, bluffs: int, repeated: int) -> bool:
    if repeated:
        return True
    return bool(replies) and bluffs / replies >= 0.05
