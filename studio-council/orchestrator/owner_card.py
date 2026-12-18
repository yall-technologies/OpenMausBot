"""Build the Owner card from core ledger rows. Every line ends in its ledger id."""


def render(rows: list[dict]) -> str:
    lines = [f"{row['statement']} ({row['id']})" for row in rows if row.get("core")]
    text = "\n".join(lines)
    if len(text.split()) > 400:
        raise ValueError("card over 400 tokens")
    return text
