"""Split one Owner message into pieces. A model may be injected; the schema is fixed."""

import re

KINDS = frozenset({
    "new_idea", "feature", "bug", "task", "question", "decision", "schedule",
    "note", "verdict", "complaint", "local_audit", "audit_ask", "story",
})


def map_terms(text: str, terms: dict[str, str]) -> str:
    mapped = text
    for heard, replacement in sorted(terms.items(), key=lambda item: -len(item[0])):
        mapped = re.sub(rf"\b{re.escape(heard)}\b", replacement, mapped, flags=re.IGNORECASE)
    return mapped


def sentences_of(text: str) -> list[str]:
    parts = re.split(r"\n+|(?<=[.!?])\s+", text.strip())
    return [part.strip() for part in parts if part.strip()]


def visible(text: str) -> str:
    cleaned = []
    for line in text.splitlines() or [text]:
        match = re.match(r"^\[[a-z_]+\]\s+(.*)$", line.strip())
        cleaned.append(match.group(1) if match else line.strip())
    return "\n".join(part for part in cleaned if part)


def orphans(text: str, pieces: list[dict]) -> list[str]:
    blob = "\n".join(piece["text"] for piece in pieces)
    return [sentence for sentence in sentences_of(visible(text)) if sentence not in blob]


def marked_pieces(text: str) -> list[dict]:
    found = []
    for line in text.splitlines():
        match = re.match(r"^\[([a-z_]+)\]\s+(.+)$", line.strip())
        if match and match.group(1) in KINDS:
            found.append({"text": match.group(2).strip(), "kind": match.group(1)})
    if found:
        return found
    body = text.strip()
    if not body:
        return []
    return [{"text": body, "kind": "note"}]


def _validated(pieces: list) -> list[dict]:
    if not isinstance(pieces, list) or not pieces:
        raise ValueError("pieces")
    for piece in pieces:
        if piece.get("kind") not in KINDS or not str(piece.get("text", "")).strip():
            raise ValueError("kind")
    return pieces


def split_message(text: str, terms: dict[str, str] | None = None, model=None) -> list[dict]:
    mapped = map_terms(text, terms or {})
    call = model or marked_pieces
    pieces = _validated(call(mapped))
    if orphans(mapped, pieces):
        pieces = _validated(call(mapped))
        if orphans(mapped, pieces):
            raise ValueError("orphan sentence")
    return pieces
