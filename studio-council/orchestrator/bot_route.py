"""Each main bot is a council model id, not one cloud model."""

COUNCILS = (
    "ceo",
    "office",
    "product",
    "design",
    "architect",
    "engineering",
    "qa-release",
    "ai-council",
    "growth",
    "money",
    "legal-safety",
    "ops-support",
    "inspector",
)


def council_model(name: str) -> str:
    if name not in COUNCILS:
        raise ValueError(f"unknown council {name}")
    return f"council-{name}"


def council_models() -> list[str]:
    return [council_model(name) for name in COUNCILS]
