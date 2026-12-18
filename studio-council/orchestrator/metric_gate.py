"""Non-code done check and the five-field metric gate."""

METRIC_FIELDS = ("name", "definition", "source", "owner", "target")
RESEARCH_LINES = ("sources allowed", "minimum number of sources", "what counts as credible", "closing recommendation")


def offer_errors(item: dict) -> list[str]:
    if item.get("kind") == "offer" and not item.get("check"):
        return ["no runnable check"]
    return []


def metric_errors(node: dict) -> list[str]:
    return [field for field in METRIC_FIELDS if not node.get(field)]


def research_brief_errors(text: str) -> list[str]:
    lowered = text.lower()
    return [line for line in RESEARCH_LINES if line not in lowered]
