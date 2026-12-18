"""One job: reject an offer sheet that is missing a fixed part or an untraced proof."""

FIXED = ("benefits", "audience", "not_for", "pass_mark", "date")


def check_sheet(sheet: dict) -> None:
    missing = [part for part in FIXED if not sheet.get(part)]
    if missing:
        raise ValueError("offer sheet missing " + ", ".join(missing))


def check_proof(proof_number: str | None, customer_source: str | None) -> None:
    if proof_number and not customer_source:
        raise ValueError("proof number has no customer-data source")


def channel_counts(rows: list[dict]) -> list[dict]:
    if not rows:
        raise ValueError("N-19 report is empty")
    for row in rows:
        for key in ("channel", "reached", "replied", "booked"):
            if key not in row:
                raise ValueError("N-19 report is missing " + key)
    return rows
