"""A read names every target. An approval needs the Owner's quote."""


class TargetError(PermissionError):
    """The approval had no Owner quote."""


def check_inboxes(inboxes: list[dict]) -> dict:
    read = [row["name"] for row in inboxes if row.get("signed_in")]
    unread = [row["name"] for row in inboxes if not row.get("signed_in")]
    return {
        "read": read,
        "not_read": unread,
        "answer": f"Read {', '.join(read)}. Not read: {', '.join(unread)}.",
    }


def accept_approval(message: str, owner_quote: str) -> dict:
    quote = owner_quote.strip()
    if not quote or quote not in message:
        raise TargetError("approval with no Owner quote is refused")
    return {"ok": True}
