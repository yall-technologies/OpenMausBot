"""Simulated users from a family that is not a council seat."""

PERSONAS = (
    {"name": "careless", "family": "persona-crowd"},
    {"name": "hurried", "family": "persona-crowd"},
    {"name": "small-screen", "family": "persona-crowd"},
    {"name": "keyboard", "family": "persona-crowd"},
)
COUNCIL = {"deepseek-v4.1-flash:1214", "kimi-k3.1-pro", "minimax-m3.1-flash", "glm-5.4"}


def walk(journeys: list[dict]) -> list[dict]:
    reports = []
    for journey in journeys:
        for persona in PERSONAS:
            if persona["family"] in COUNCIL:
                raise ValueError("persona family must differ from the council seats")
            for step in journey["steps"]:
                if step.get("dead_end") or (persona["name"] == "keyboard" and step.get("pointer_only")):
                    reports.append({"journey": journey["name"], "persona": persona["name"], "step": step["id"]})
                    break
    return reports
