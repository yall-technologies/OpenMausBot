"""One job: ask once for a missing trade pack, and refuse a contradicted fact."""

from orchestrator.db import trade_io


def setup_card(conn, trade: str, asked_at: str) -> str | None:
    if trade_io.fact_count(conn, trade) or trade_io.card_sent(conn, trade):
        return None
    trade_io.ask_card(conn, trade, asked_at)
    return f"setup card: practitioner sitting for {trade}"


def gate(conn, trade: str, text: str) -> str | None:
    for fact_id, claim in trade_io.facts(conn, trade):
        if _contradicts(claim, text):
            return str(fact_id)
    return None


def _contradicts(claim: str, text: str) -> bool:
    claim_words = set(claim.lower().split())
    for sentence in text.split("."):
        words = set(sentence.lower().split())
        if not words or sentence.strip().lower() == claim.lower():
            continue
        if len(claim_words & words) / len(claim_words) >= 0.6:
            return True
    return False
