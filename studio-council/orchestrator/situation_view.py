"""Five-line situation view built from rows, never from a model."""

def build_situation(open_items: list[dict], catalog: list[str], edges: list[str], problems: list[str], forecast: str, verdict: str) -> str:
    lines = [
        "What is going on: " + "; ".join(f"{item['title']} ({item['status']})" for item in open_items),
        "Where things are: " + "; ".join(catalog),
        "What is connected: " + "; ".join(edges),
        "What problems exist: " + "; ".join(problems),
        f"Will it work: forecast {forecast}; last verdict {verdict}",
    ]
    text = "\n".join(lines)
    if len(text.split()) > 400:
        raise ValueError("situation view over 400 tokens")
    return text


def result_states_change(result: str) -> bool:
    return "changed in the picture" in result.lower()
