"""Decide whether a message is an Owner capture, and match panic words first."""

PANIC_PHRASES = ("local audit", "audit this", "stop and audit")


def writer_kind(author: str, source: str) -> str:
    if source == "proxy" or author.startswith("proxy"):
        return "proxy"
    if author.startswith("bot") or author.startswith("@"):
        return "bot"
    return "owner"


def panic_target(body: str) -> str | None:
    stripped = body.strip()
    lowered = stripped.lower()
    for phrase in PANIC_PHRASES:
        if lowered.startswith(phrase):
            rest = stripped[len(phrase):].strip()
            return rest or "last"
    return None


def accept(message: dict) -> dict:
    kind = writer_kind(message.get("author", ""), message.get("source", ""))
    target = panic_target(message.get("body", "")) if kind == "owner" else None
    return {"take": kind == "owner", "writer": kind, "panic": target}
