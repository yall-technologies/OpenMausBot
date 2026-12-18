"""Say an idea back, and turn the requester's answer into an acceptance test."""


def read_back(idea: str, journeys: list[str]) -> dict:
    question = None if "example" in idea.lower() else "Which detail is missing, with one example?"
    mocks = {journey: f"<a href='#{journey}'>{journey}</a>" for journey in journeys}
    return {"question": question, "mocks": mocks, "said": idea}


def reaction_to_test(journey: str, answer: str) -> str:
    name = "".join(ch for ch in journey.lower() if ch.isalnum()) or "journey"
    return f"def test_{name}():\n    assert {answer!r} in page\n"
