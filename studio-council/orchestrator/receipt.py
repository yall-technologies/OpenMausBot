"""Build the receipt line from rows. No model writes it, and it claims no past work."""

PAST_CLAIMS = ("already", "yesterday", "last time", "we did", "as before")


def back_by(now_hhmm: str, queue_depth: int) -> str:
    hour, minute = (int(part) for part in now_hhmm.split(":"))
    minute += max(queue_depth, 1)
    hour = (hour + minute // 60) % 24
    minute = minute % 60
    return f"{hour:02d}:{minute:02d}"


def receipt_line(count: int, when_hhmm: str) -> str:
    line = f"Got it, {count} pieces. Reading now, back by {when_hhmm}."
    return guard_receipt(line)


def guard_receipt(line: str) -> str:
    lowered = line.lower()
    if any(phrase in lowered for phrase in PAST_CLAIMS):
        raise ValueError("past work claim")
    return line
